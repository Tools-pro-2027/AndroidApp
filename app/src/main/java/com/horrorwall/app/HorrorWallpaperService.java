package com.horrorwall.app;

import android.service.wallpaper.WallpaperService;
import android.view.SurfaceHolder;
import android.graphics.*;
import android.os.*;
import java.util.Random;

public class HorrorWallpaperService extends WallpaperService {

    @Override
    public Engine onCreateEngine() { return new HorrorEngine(); }

    class HorrorEngine extends Engine {
        Handler handler=new Handler(Looper.getMainLooper());
        Paint p=new Paint(3);
        Random random=new Random();
        boolean visible=false;
        float phase=0;
        int frame=0;

        Runnable runner=new Runnable() {
            @Override public void run() { drawFrame(); }
        };

        @Override
        public void onVisibilityChanged(boolean v) {
            visible=v;
            if(v) drawFrame();
            else handler.removeCallbacks(runner);
        }

        @Override
        public void onSurfaceChanged(SurfaceHolder h,int w,int height,int f) {
            super.onSurfaceChanged(h,w,height,f);
            drawFrame();
        }

        @Override
        public void onDestroy() {
            visible=false;
            handler.removeCallbacks(runner);
            super.onDestroy();
        }

        void drawFrame() {
            Canvas c=null;
            try {
                c=getSurfaceHolder().lockCanvas();
                if(c!=null) render(c);
            } catch(Exception ignored) {
            } finally {
                if(c!=null) {
                    try { getSurfaceHolder().unlockCanvasAndPost(c); }
                    catch(Exception ignored) {}
                }
            }
            handler.removeCallbacks(runner);
            if(visible) handler.postDelayed(runner,65);
        }

        void render(Canvas c) {
            int w=c.getWidth(),h=c.getHeight();
            c.drawColor(Color.rgb(3,2,5));
            phase+=.09f;
            float cx=w/2f+(float)Math.sin(phase)*w*.035f;
            float cy=h/2f;

            p.setColor(Color.rgb(28,24,30));
            c.drawOval(cx-w*.26f,cy-h*.30f, cx+w*.26f,cy+h*.32f,p);

            p.setColor(Color.rgb(255,0,20));
            float ey=cy-h*.08f;
            float ex=w*.11f;
            float er=w*.045f;
            c.drawCircle(cx-ex,ey,er,p);
            c.drawCircle(cx+ex,ey,er,p);

            float open=Math.abs((float)Math.sin(phase*1.8f));
            p.setColor(Color.BLACK);
            c.drawOval(cx-w*.09f,cy+h*.07f, cx+w*.09f,cy+h*(.13f+.18f*open),p);

            for(int i=0;i<9;i++) {
                p.setColor(Color.argb(180,190,0,20));
                float x=random.nextInt(Math.max(1,w));
                float y=random.nextInt(Math.max(1,h));
                c.drawRect(x,y,x+w*.15f,y+3,p);
            }

            p.setColor(Color.rgb(190,10,25));
            p.setTextSize(Math.max(20,w*.05f));
            for(int i=0;i<15;i++) {
                float x=i*w/15f;
                float y=(frame*6+i*70)%h;
                c.drawText(i%2==0?"0 1 7":"9 4 2",x,y,p);
            }
            frame++;
        }
    }
}
