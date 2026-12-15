package studio.lasereyes.link;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.hardware.Camera;
import android.net.Uri;
import android.os.Bundle;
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
    SurfaceView preview;
    TextView status;
    Button start,quality,flip;
    Camera camera;
    int width,height,rotation;
    boolean ready,front=false,hd=false,active;
    String host;
    int port;
    byte[] key;
    final ExecutorService worker=Executors.newSingleThreadExecutor();
    volatile Session session;

    static final class Session {
        final Socket socket=new Socket();
        final AtomicBoolean busy=new AtomicBoolean();
        final byte[] nonce=new byte[12];
        int sequence;
        DataOutputStream out;
        Session(){new SecureRandom().nextBytes(nonce);}
        void close(){try{socket.close();}catch(IOException ignored){}}
    }
    Button button(LinearLayout layout,String text,View.OnClickListener click){
        Button b=new Button(this);
        b.setText(text);b.setAllCaps(false);b.setOnClickListener(click);
        layout.addView(b,new LinearLayout.LayoutParams(-1,-2));return b;
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        LinearLayout root=new LinearLayout(this);
        root.setBackgroundColor(0xff10111a);
        preview=new SurfaceView(this);
        preview.getHolder().addCallback(this);
        root.addView(preview,new LinearLayout.LayoutParams(0,-1,1));
        LinearLayout side=new LinearLayout(this);
        side.setOrientation(LinearLayout.VERTICAL);side.setGravity(Gravity.CENTER);
        side.setPadding(16,12,16,12);
        root.addView(side,new LinearLayout.LayoutParams((int)(220*getResources().getDisplayMetrics().density),-1));
        status=new TextView(this);status.setTextSize(15);status.setTextColor(0xffc7b3ff);
        status.setGravity(Gravity.CENTER);
        side.addView(status,new LinearLayout.LayoutParams(-1,0,1));
        start=button(side,"Начать",v->{if(session==null)begin();else stop("Остановлено");});
        flip=button(side,"Сменить камеру",v->{front=!front;restart();});
        quality=button(side,"Качество: 480p",v->{hd=!hd;quality.setText(hd?"Качество: 720p":"Качество: 480p");restart();});
        setContentView(root);pair(getIntent());
    }
    void restart(){boolean was=session!=null;stop("Готово");if(was)begin();}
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
        if(camera!=null){camera.setPreviewCallback(null);camera.release();camera=null;}
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if(start!=null){start.setText("Начать");status.setText(message);}
    }
    void begin(){
        if(host==null){status.setText("Открой QR с компьютера в браузере и нажми «Подключить»");return;}
        if(!active||!ready||session!=null)return;
        if(checkSelfPermission("android.permission.CAMERA")!=PackageManager.PERMISSION_GRANTED){
            requestPermissions(new String[]{"android.permission.CAMERA"},1);return;
        }
        Session s=new Session();session=s;
        start.setText("Стоп");status.setText("Подключение…");
        final String ip=host;final int p=port;
        worker.execute(()->{
            try{
                s.socket.connect(new InetSocketAddress(ip,p),4000);
                s.socket.setTcpNoDelay(true);s.socket.setSoTimeout(3500);
                s.out=new DataOutputStream(s.socket.getOutputStream());
                runOnUiThread(()->{if(session==s)open(s);});
            }catch(Exception e){fail(s);}
        });
    }
    void fail(Session s){runOnUiThread(()->{if(session==s)stop("Нет связи · проверь Wi-Fi и QR");});}
    void open(Session s){
        try{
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
                int d=Math.abs(z.width-(hd?1280:854))+2*Math.abs(z.height-(hd?720:480));
                if(d<score&&z.width<=1920&&z.height<=1080){score=d;width=z.width;height=z.height;}
            }
            if(score==Integer.MAX_VALUE)throw new IOException();
            params.setPreviewSize(width,height);params.setPreviewFormat(ImageFormat.NV21);
            if(params.getSupportedFocusModes().contains("continuous-video"))params.setFocusMode("continuous-video");
            camera.setParameters(params);
            int angle=getWindowManager().getDefaultDisplay().getRotation()*90;
            rotation=(info.orientation+(front?angle:360-angle))%360;
            camera.setDisplayOrientation(front?(360-rotation)%360:rotation);
            camera.setPreviewDisplay(preview.getHolder());
            final int w=width,h=height,r=rotation,q=hd?78:68;
            final byte[] secret=key;
            camera.setPreviewCallback((data,c)->{
                if(session!=s||data==null||!s.busy.compareAndSet(false,true))return;
                worker.execute(()->send(s,data,w,h,r,q,secret));
            });
            camera.startPreview();
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            status.setText("Камера · "+w+"×"+h);
        }catch(Exception e){stop("Камера недоступна · закрой iVCam");}
    }
    void send(Session s,byte[] data,int w,int h,int r,int q,byte[] secret){
        try{
            ByteArrayOutputStream buf=new ByteArrayOutputStream(100000);
            buf.write(r/90);
            if(!new YuvImage(data,ImageFormat.NV21,w,h,null).compressToJpeg(new Rect(0,0,w,h),q,buf))throw new IOException();
            ByteBuffer.wrap(s.nonce,8,4).putInt(++s.sequence);
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE,new SecretKeySpec(secret,"AES"),new GCMParameterSpec(128,s.nonce));
            byte[] frame=cipher.doFinal(buf.toByteArray());
            s.out.writeInt(frame.length);s.out.write(s.nonce);s.out.write(frame);
            if(s.socket.getInputStream().read()!=1)throw new IOException();
            if(s.sequence==1)runOnUiThread(()->{if(session==s)status.setText("В эфире · "+w+"×"+h+"\n"+host);});
        }catch(Exception e){fail(s);}
        finally{s.busy.set(false);}
    }
}
