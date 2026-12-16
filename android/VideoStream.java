package studio.lasereyes.link;

import android.annotation.SuppressLint;
import android.content.Context;
import android.hardware.camera2.*;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaFormat;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Range;
import android.util.Size;
import android.view.Surface;
import android.view.SurfaceHolder;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicInteger;

/** Camera2 sends frames straight to the AVC encoder and the preview surface. */
final class VideoStream {
    interface Sink {
        boolean send(byte[] frame) throws Exception;
        void failed();
    }

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Sink sink;
    private volatile boolean closed;
    private CameraDevice camera;
    private CameraCaptureSession capture;
    private MediaCodec encoder;
    private Surface input;
    private int rotation;
    private int maxBitrate;
    private volatile int bitrate;
    private Thread drain;
    final AtomicInteger captured = new AtomicInteger();
    int width, height;

    VideoStream(Sink sink) { this.sink = sink; }

    @SuppressLint("MissingPermission")
    void open(Context context, SurfaceHolder preview, boolean front, int mode, int angle)
            throws Exception {
        CameraManager manager = (CameraManager) context.getSystemService(Context.CAMERA_SERVICE);
        for (String id : manager.getCameraIdList()) {
            CameraCharacteristics info = manager.getCameraCharacteristics(id);
            int lens = front ? CameraCharacteristics.LENS_FACING_FRONT : CameraCharacteristics.LENS_FACING_BACK;
            if (info.get(CameraCharacteristics.LENS_FACING) != lens) continue;
            android.hardware.camera2.params.StreamConfigurationMap map =
                    info.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
            if (map == null) continue;
            Size[] sizes = map.getOutputSizes(MediaCodec.class);
            if (sizes == null) continue;
            int best = Integer.MAX_VALUE;
            int goal = new int[]{360,480,720}[mode];
            for (Size z : sizes) {
                int w = z.getWidth(), h = z.getHeight();
                if (w>1280 || h>720 || w<320 || h<240 || w<h) continue;
                if (!Arrays.asList(map.getOutputSizes(SurfaceHolder.class)).contains(z)) continue;
                long min = map.getOutputMinFrameDuration(MediaCodec.class,z);
                int score = 4*Math.abs(h-goal)+Math.abs(w-goal*16/9)+(min>35000000?5000:0);
                if (score<best) { best=score; width=w; height=h; }
            }
            if (best==Integer.MAX_VALUE) continue;
            Range<Integer> target=null;
            for (Range<Integer> r: info.get(CameraCharacteristics.CONTROL_AE_AVAILABLE_TARGET_FPS_RANGES)) {
                if(r.getUpper()==30 && (target==null || r.getLower()>target.getLower())) target=r;
            }
            final Range<Integer> fps=target;
            rotation=(info.get(CameraCharacteristics.SENSOR_ORIENTATION)+(front?angle:360-angle))%360;
            maxBitrate=new int[]{430000,850000,1600000}[mode];
            bitrate=maxBitrate;
            MediaFormat fmt=MediaFormat.createVideoFormat("video/avc", width,height);
            fmt.setInteger(MediaFormat.KEY_COLOR_FORMAT,MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface);
            fmt.setInteger(MediaFormat.KEY_BIT_RATE,bitrate);
            fmt.setInteger(MediaFormat.KEY_FRAME_RATE,30);
            fmt.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1);
            fmt.setInteger(MediaFormat.KEY_PRIORITY,0);
            fmt.setInteger(MediaFormat.KEY_PROFILE,MediaCodecInfo.CodecProfileLevel.AVCProfileBaseline);
            if (android.os.Build.VERSION.SDK_INT>=29) fmt.setInteger(MediaFormat.KEY_MAX_B_FRAMES,0);
            encoder=MediaCodec.createEncoderByType("video/avc");
            encoder.configure(fmt,null,null,MediaCodec.CONFIGURE_FLAG_ENCODE);
            input=encoder.createInputSurface();
            encoder.start();
            preview.setFixedSize(width,height);
            manager.openCamera(id,new CameraDevice.StateCallback(){
                @Override public void onOpened(CameraDevice d){
                    if(closed){d.close();return;}
                    camera=d;
                    try{configure(preview.getSurface(),fps);}catch(Exception e){sink.failed();}
                }
                @Override public void onDisconnected(CameraDevice d){d.close();if(!closed)sink.failed();}
                @Override public void onError(CameraDevice d,int code){d.close();if(!closed)sink.failed();}
            },ui);
            return;
        }
        throw new IOException("No AVC camera profile");
    }

    private void configure(Surface view,Range<Integer> fps) throws Exception {
        CaptureRequest.Builder request=camera.createCaptureRequest(CameraDevice.TEMPLATE_RECORD);
        request.addTarget(input);
        request.addTarget(view);
        if(fps!=null)request.set(CaptureRequest.CONTROL_AE_TARGET_FPS_RANGE,fps);
        camera.createCaptureSession(Arrays.asList(view,input),new CameraCaptureSession.StateCallback(){
            @Override public void onConfigured(CameraCaptureSession s){
                if(closed){s.close();return;}
                capture=s;
                try{
                    capture.setRepeatingRequest(request.build(),new CameraCaptureSession.CaptureCallback(){
                        @Override public void onCaptureCompleted(CameraCaptureSession s,CaptureRequest req,TotalCaptureResult result){
                            captured.incrementAndGet();
                        }
                    },ui);
                    drain=new Thread(VideoStream.this::encode,"Lens-AVC");
                    drain.start();
                }catch(Exception e){sink.failed();}
            }
            @Override public void onConfigureFailed(CameraCaptureSession s){if(!closed)sink.failed();}
        },ui);
    }

    void adapt(int fps,long delay){
        if(delay>190 || fps<20)bitrate=Math.max(210000,bitrate*3/4);
        else if(delay<70 && fps>=28)bitrate=Math.min(maxBitrate,bitrate+45000);
    }

    private void encode(){
        MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
        byte[] config=new byte[0];
        boolean waiting=false;
        int previous=bitrate;
        try{
            while(!closed){
                int index=encoder.dequeueOutputBuffer(info,30000);
                if(index==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED){
                    MediaFormat fmt=encoder.getOutputFormat();
                    ByteBuffer a=fmt.getByteBuffer("csd-0"), b=fmt.getByteBuffer("csd-1");
                    if(a!=null && b!=null){
                        ByteBuffer data=ByteBuffer.allocate(a.remaining()+b.remaining());
                        config=data.put(a).put(b).array();
                    }
                }
                if(index<0)continue;
                boolean sync=(info.flags & MediaCodec.BUFFER_FLAG_KEY_FRAME)!=0;
                byte[] packet;
                try{
                    if(info.size==0)continue;
                    ByteBuffer data=encoder.getOutputBuffer(index);
                    data.position(info.offset);data.limit(info.offset+info.size);
                    if((info.flags&MediaCodec.BUFFER_FLAG_CODEC_CONFIG)!=0){
                        config=new byte[info.size];data.get(config);continue;
                    }
                    if(waiting && !sync)continue;
                    ByteBuffer out=ByteBuffer.allocate(9+info.size+(sync?config.length:0));
                    out.put((byte)(16+rotation/90)).putLong(info.presentationTimeUs);
                    if(sync)out.put(config);
                    packet=out.put(data).array();
                }finally{encoder.releaseOutputBuffer(index,false);}
                if(closed)break;
                boolean delivered=sink.send(packet);
                if(!delivered && !waiting){
                    Bundle force=new Bundle();
                    force.putInt(MediaCodec.PARAMETER_KEY_REQUEST_SYNC_FRAME,0);
                    try{encoder.setParameters(force);}catch(RuntimeException ignored){}
                }
                waiting=!delivered;
                if(previous!=bitrate){
                    previous=bitrate;
                    Bundle update=new Bundle();
                    update.putInt(MediaCodec.PARAMETER_KEY_VIDEO_BITRATE,previous);
                    try{encoder.setParameters(update);}catch(RuntimeException ignored){}
                }
            }
        }catch(Exception e){if(!closed)sink.failed();}
        finally{encoder.release();}
    }

    void close(){
        closed=true;
        if(capture!=null)capture.close();
        if(camera!=null)camera.close();
        if(input!=null)input.release();
        if(encoder!=null && drain==null)encoder.release();
    }
}
