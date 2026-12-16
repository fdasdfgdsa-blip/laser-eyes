package studio.lasereyes.link;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.hardware.Camera;
import android.net.Uri;
import android.os.Bundle;
import android.net.wifi.WifiManager;
import android.os.SystemClock;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.security.SecureRandom;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.crypto.Cipher;
import javax.crypto.spec.*;

@SuppressWarnings("deprecation")
public final class Main extends Activity implements SurfaceHolder.Callback {
    final class CameraPreview extends SurfaceView {
        int frameW = 16, frameH = 9, angle;
        CameraPreview() { super(Main.this); }

        void setFrame(int w, int h, int rotation) {
            frameW = w;
            frameH = h;
            angle = rotation;
            requestLayout();
        }

        @Override protected void onMeasure(int widthSpec, int heightSpec) {
            int[] size = CaptureProfile.fit(MeasureSpec.getSize(widthSpec),
                    MeasureSpec.getSize(heightSpec), frameW, frameH, angle);
            setMeasuredDimension(size[0], size[1]);
        }
    }

    CameraPreview preview;
    TextView status;
    Button start,quality,flip,format;
    Camera camera;
    int width,height,rotation;
    boolean ready,front=false,active;
    int mode=1, aspect=0;
    boolean avc=true;
    Button codec;
    WifiManager.WifiLock wifi;
    String host;
    int port;
    byte[] key;
    final ExecutorService worker=Executors.newSingleThreadExecutor();
    volatile Session session;

    static final class Session {
        final Socket socket=new Socket();
        final AtomicBoolean busy=new AtomicBoolean();
        final byte[] nonce=new byte[12];
        // Keep a small window of in-flight frames instead of blocking capture on each reply.
        final Semaphore window;
        volatile VideoStream stream;
        final ArrayBlockingQueue<Long> pending=new ArrayBlockingQueue<>(12);
        int sequence;
        volatile int jpegQuality;
        DataOutputStream out;
        Session(boolean avc){window=new Semaphore(avc?12:3);new SecureRandom().nextBytes(nonce);}
        void close(){try{socket.close();}catch(IOException ignored){} if(stream!=null)stream.close();}
    }
    int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    Button button(LinearLayout layout, String text, View.OnClickListener click) {
        Button b = new Button(this);
        b.setText(text);
        b.setTextSize(14);
        b.setAllCaps(false);
        b.setOnClickListener(click);
        b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(0xff303145));
        layout.addView(b, new LinearLayout.LayoutParams(-1, dp(48)));
        return b;
    }

    interface Selection { void select(int index); }

    void choose(Button button, String title, String[] choices, int current, Selection apply) {
        new AlertDialog.Builder(this).setTitle(title)
            .setSingleChoiceItems(choices, current, (dialog, index) -> {
                dialog.dismiss();
                if (index == current) return;
                apply.select(index);
                button.setText(choices[index]);
                if (session != null) {
                    stop("Переключение…");
                    begin();
                }
            }).setNegativeButton("Отмена", null).show();
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setBackgroundColor(0xff080910);
        FrameLayout stage = new FrameLayout(this);
        root.addView(stage, new LinearLayout.LayoutParams(0, -1, 1));
        preview = new CameraPreview();
        preview.getHolder().addCallback(this);
        stage.addView(preview, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));

        LinearLayout side = new LinearLayout(this);
        side.setOrientation(LinearLayout.VERTICAL);
        side.setBackgroundColor(0xff171821);
        side.setPadding(dp(10), dp(6), dp(10), dp(6));
        root.addView(side, new LinearLayout.LayoutParams(dp(222), -1));
        status = new TextView(this);
        status.setTextSize(14);
        status.setTextColor(0xffd5c9ff);
        status.setGravity(Gravity.CENTER);
        status.setMinHeight(dp(54));
        side.addView(status, new LinearLayout.LayoutParams(-1, -2));
        start = button(side, "Начать", v -> {
            if (session == null) begin();
            else stop("Остановлено");
        });
        start.setBackgroundTintList(android.content.res.ColorStateList.valueOf(0xffb49aff));
        start.setTextColor(0xff170d30);

        ScrollView scroll = new ScrollView(this);
        side.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        LinearLayout settings = new LinearLayout(this);
        settings.setOrientation(LinearLayout.VERTICAL);
        scroll.addView(settings);
        String[] lenses = {"Основная камера", "Фронтальная камера"};
        String[] sizes = {"360p · экономия", "480p · баланс", "720p · детали"};
        String[] ratios = {"Формат · авто", "16:9 · широкий", "4:3 · классический"};
        String[] formats = {"H.264 · до 30 FPS", "JPEG · резерв"};
        flip = button(settings, lenses[0], v -> choose(flip, "Камера", lenses,
                front ? 1 : 0, i -> front = i == 1));
        quality = button(settings, sizes[mode], v -> choose(quality, "Разрешение", sizes,
                mode, i -> mode = i));
        format = button(settings, ratios[aspect], v -> choose(format, "Предпочтительный формат",
                ratios, aspect, i -> aspect = i));
        codec = button(settings, formats[0], v -> choose(codec, "Передача по Wi-Fi", formats,
                avc ? 0 : 1, i -> avc = i == 0));
        setContentView(root);
        pair(getIntent());
    }
    @Override protected void onNewIntent(Intent intent){super.onNewIntent(intent);pair(intent);}
    void pair(Intent intent){
        stop("Сканируй QR на ПК и нажми «Подключить» на странице в браузере");
        host=null;
        Uri uri=intent.getData();
        if(uri==null)return;
        try{
            String ip=uri.getQueryParameter("ip");
            if(ip==null||!ip.matches("[0-9.]+")||!InetAddress.getByName(ip).isSiteLocalAddress())throw new IllegalArgumentException();
            int p=Integer.parseInt(uri.getQueryParameter("port"));
            String hex=uri.getQueryParameter("key");
            if(p<1024||p>65535||hex==null||!hex.matches("[0-9a-f]{64}"))throw new IllegalArgumentException();
            key=new byte[32];
            for(int i=0;i<32;i++)key[i]=(byte)Integer.parseInt(hex.substring(i*2,i*2+2),16);
            port=p;host=ip;
            status.setText("ПК "+host+"\nКод "+hex.substring(0,6)+"\nСверь код с ПК перед стартом");
        }catch(Exception e){status.setText("Неверная ссылка");}
    }
    @Override protected void onResume(){super.onResume();active=true;}
    @Override protected void onPause(){active=false;stop("Пауза · нажми «Начать»");super.onPause();}
    @Override protected void onDestroy(){worker.shutdownNow();super.onDestroy();}
    public void surfaceCreated(SurfaceHolder h){ready=true;}
    public void surfaceChanged(SurfaceHolder h,int f,int w,int v){}
    public void surfaceDestroyed(SurfaceHolder h){ready=false;stop("Пауза");}
    @Override public void onRequestPermissionsResult(int code,String[] perms,int[] result){
        if(result.length>0&&result[0]==PackageManager.PERMISSION_GRANTED)preview.post(this::begin);
        else status.setText("Нужен доступ к камере");
    }
    void stop(String message){
        Session old=session;session=null;
        if(old!=null)old.close();
        if(wifi!=null&&wifi.isHeld())wifi.release();
        wifi=null;
        if(camera!=null){camera.setPreviewCallbackWithBuffer(null);camera.release();camera=null;}
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if(start!=null){start.setText("Начать");status.setText(message);}
    }
    void begin(){
        if(host==null){status.setText("Открой QR с компьютера в браузере и нажми «Подключить»");return;}
        if(!active||!ready||session!=null)return;
        if(checkSelfPermission("android.permission.CAMERA")!=PackageManager.PERMISSION_GRANTED){
            requestPermissions(new String[]{"android.permission.CAMERA"},1);return;
        }
        Session s=new Session(avc);session=s;
        start.setText("Стоп");status.setText("Подключение…");
        final String ip=host;final int p=port;
        worker.execute(()->{
            try{
                s.socket.connect(new InetSocketAddress(ip,p),4000);
                s.socket.setTcpNoDelay(true);s.socket.setSoTimeout(7000);
                s.out=new DataOutputStream(new BufferedOutputStream(s.socket.getOutputStream(),262144));
                new Thread(()->acknowledge(s),"Lens-ACK").start();
                runOnUiThread(()->{if(session==s)open(s);});
            }catch(Exception e){fail(s);}
        });
    }
    void fail(Session s){runOnUiThread(()->{if(session==s)stop("Нет связи · проверь Wi-Fi и QR");});}
    void open(Session s){
        try{
            try{
                WifiManager manager=(WifiManager)getApplicationContext().getSystemService(WIFI_SERVICE);
                wifi=manager.createWifiLock(android.os.Build.VERSION.SDK_INT>=29?
                    WifiManager.WIFI_MODE_FULL_LOW_LATENCY:WifiManager.WIFI_MODE_FULL_HIGH_PERF,"LensLink:Camera");
                wifi.acquire();
            }catch(RuntimeException ignored){wifi=null;}
            if(avc){
                final byte[] secret=key;
                s.stream=new VideoStream(new VideoStream.Sink(){
                    @Override public boolean send(byte[] data) throws Exception {
                        if(session!=s || !s.window.tryAcquire(45,TimeUnit.MILLISECONDS))return false;
                        transmit(s,data,secret);
                        return true;
                    }
                    @Override public void failed(){runOnUiThread(()->{
                        if(session==s)stop("Сбой H.264. Выбери JPEG или другой размер");
                    });}
                });
                s.stream.open(this,preview.getHolder(),front,mode,aspect,getWindowManager().getDefaultDisplay().getRotation()*90);
                width=s.stream.width;height=s.stream.height;
                preview.setFrame(width,height,s.stream.rotation);
                getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                status.setText("H.264 · "+width+"×"+height);
                return;
            }
            preview.getHolder().setSizeFromLayout();
            Camera.CameraInfo info=new Camera.CameraInfo();
            int id=0;
            for(;id<Camera.getNumberOfCameras();id++){
                Camera.getCameraInfo(id,info);
                if(info.facing==(front?1:0))break;
            }
            camera=Camera.open(id);
            Camera.Parameters params=camera.getParameters();
            int score=Integer.MAX_VALUE;
            for(Camera.Size z:params.getSupportedPreviewSizes()){
                int d=CaptureProfile.score(z.width,z.height,mode,aspect,0);
                if(d<score){score=d;width=z.width;height=z.height;}
            }
            if(score==Integer.MAX_VALUE)throw new IOException();
            params.setPreviewSize(width,height);params.setPreviewFormat(ImageFormat.NV21);
            if(params.getSupportedFocusModes().contains("continuous-video"))params.setFocusMode("continuous-video");
            camera.setParameters(params);
            int angle=getWindowManager().getDefaultDisplay().getRotation()*90;
            rotation=(info.orientation+(front?angle:360-angle))%360;
            preview.setFrame(width,height,rotation);
            camera.setDisplayOrientation(front?(360-rotation)%360:rotation);
            camera.setPreviewDisplay(preview.getHolder());
            final int w=width,h=height,r=rotation;
            s.jpegQuality=new int[]{42,55,72}[mode];
            int[] range=null;
            for(int[] option:params.getSupportedPreviewFpsRange()){
                if(option[1]==30000 && (range==null||option[0]>range[0]))range=option;
            }
            if(range!=null){
                try{params.setPreviewFpsRange(range[0],range[1]);camera.setParameters(params);}
                catch(RuntimeException ignored){}
            }
            final byte[] secret=key;
            for(int i=0;i<3;i++)camera.addCallbackBuffer(new byte[w*h*3/2]);
            camera.setPreviewCallbackWithBuffer((data,c)->{
                if(session!=s||data==null)return;
                if(!s.busy.compareAndSet(false,true)){c.addCallbackBuffer(data);return;}
                if(!s.window.tryAcquire()){s.busy.set(false);c.addCallbackBuffer(data);return;}
                worker.execute(()->{
                    try{send(s,data,w,h,r,s.jpegQuality,secret);}
                    finally{runOnUiThread(()->{if(session==s&&camera==c)c.addCallbackBuffer(data);});}
                });
            });
            camera.startPreview();
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            status.setText("Камера · "+w+"×"+h);
        }catch(Exception e){stop(avc?"Попробуй другой размер или JPEG":"Камера занята");}
    }
    void acknowledge(Session s){
        try{
            InputStream in=s.socket.getInputStream();
            long start=SystemClock.elapsedRealtime();
            int count=0;
            while(session==s){
                if(in.read()!=1)throw new IOException();
                Long sent=s.pending.poll();
                if(sent==null)throw new IOException();
                long now=SystemClock.elapsedRealtime();
                long latency=now-sent;
                s.window.release();
                count++;
                if(now-start>=1000){
                    final int fps=Math.round(count*1000f/(now-start));
                    final int cameraFps=s.stream==null?0:Math.round(s.stream.captured.getAndSet(0)*1000f/(now-start));
                    if(s.stream!=null)s.stream.adapt(fps,latency);
                    start=now;count=0;
                    if(latency>160||fps<12)s.jpegQuality=Math.max(32,s.jpegQuality-6);
                    else if(latency<75&&fps>=22)s.jpegQuality=Math.min(new int[]{48,65,76}[mode],s.jpegQuality+2);
                    runOnUiThread(()->{
                        if(session==s)status.setText((s.stream!=null?"Камера "+cameraFps+" · ПК ":"JPEG · ПК ")+fps+" FPS\n"+width+"×"+height+" · "+latency+" мс");
                    });
                }
            }
        }catch(IOException e){fail(s);}
    }
    void send(Session s,byte[] data,int w,int h,int r,int q,byte[] secret){
        try{
            ByteArrayOutputStream buf=new ByteArrayOutputStream(100000);
            buf.write(r/90);
            if(!new YuvImage(data,ImageFormat.NV21,w,h,null).compressToJpeg(new Rect(0,0,w,h),q,buf))throw new IOException();
            transmit(s,buf.toByteArray(),secret);
        }catch(Exception e){fail(s);}
        finally{s.busy.set(false);}
    }
    void transmit(Session s, byte[] data, byte[] secret) throws Exception {
            ByteBuffer.wrap(s.nonce,8,4).putInt(++s.sequence);
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE,new SecretKeySpec(secret,"AES"),new GCMParameterSpec(128,s.nonce));
            byte[] frame=cipher.doFinal(data);
            s.pending.add(SystemClock.elapsedRealtime());
            s.out.writeInt(frame.length);s.out.write(s.nonce);s.out.write(frame);s.out.flush();
            if(s.sequence==1)runOnUiThread(()->{if(session==s)status.setText("В эфире · "+width+"×"+height+"\n"+host);});
    }
}

