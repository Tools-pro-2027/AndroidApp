package com.horrorwall.app;

import android.content.Context;
import android.graphics.*;
import android.view.View;
import java.util.Random;

public class HorrorFaceView extends View {
    Paint p = new Paint(3);
    Random random = new Random();
    float phase = 0;
    int frame = 0;

    public HorrorFaceView(Context c) {
        super(c);
        setLayerType(View.LAYER_TYPE_SOFTWARE,null);
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        float w=getWidth(), h=getHeight();
        if(w==0 || h==0) return;
        c.drawColor(Color.rgb(5,3,7));
        phase += 0.10f;
        float shake=(float)Math.sin(phase*2.1f)*w*.025f;
        float cx=w/2+shake;
        float cy=h/2;

        for(int i=0;i<25;i++) {
            p.setColor(i%2==0 ? Color.argb(100,150,0,15) : Color.argb(70,70,10,20));
            float x=(i*83+frame*2)%w;
            float y=(i*47+frame*4)%h;
            c.drawRect(x,y,x+2,y+15,p);
        }

        p.setColor(Color.rgb(13,10,15));
        c.drawOval(cx-w*.32f,cy-h*.39f, cx+w*.32f,cy+h*.40f,p);

        p.setShader(new LinearGradient(cx-w*.25f,cy-h*.3f, cx+w*.2f,cy+h*.35f,
            new int[]{Color.rgb(85,75,78), Color.rgb(22,18,23), Color.BLACK},
            null,Shader.TileMode.CLAMP));
        c.drawOval(cx-w*.25f,cy-h*.34f, cx+w*.25f,cy+h*.35f,p);
        p.setShader(null);

        float eyeY=cy-h*.09f;
        float eyeX=w*.105f;
        float eyeR=w*.042f;

        p.setColor(Color.BLACK);
        c.drawOval(cx-eyeX-eyeR*1.4f,eyeY-eyeR, cx-eyeX+eyeR*1.4f,eyeY+eyeR,p);
        c.drawOval(cx+eyeX-eyeR*1.4f,eyeY-eyeR, cx+eyeX+eyeR*1.4f,eyeY+eyeR,p);

        p.setColor(Color.rgb(255,0,15));
        c.drawCircle(cx-eyeX,eyeY,eyeR*.65f,p);
        c.drawCircle(cx+eyeX,eyeY,eyeR*.65f,p);

        p.setColor(Color.WHITE);
        c.drawCircle(cx-eyeX,eyeY,eyeR*.17f,p);
        c.drawCircle(cx+eyeX,eyeY,eyeR*.17f,p);

        float open=Math.abs((float)Math.sin(phase*1.7f));
        p.setColor(Color.BLACK);
        c.drawOval(cx-w*.105f,cy+h*.07f, cx+w*.105f,cy+h*(.13f+.22f*open),p);

        p.setColor(Color.rgb(190,15,25));
        p.setStrokeWidth(2);
        c.drawLine(cx-w*.07f,cy+h*.12f, cx+w*.07f,cy+h*.12f,p);

        for(int i=0;i<9;i++) {
            float y=random.nextInt(Math.max(1,(int)h));
            float x=random.nextInt(Math.max(1,(int)w));
            p.setColor(Color.argb(170,255,0,20));
            c.drawRect(x,y,x+w*.13f,y+3,p);
        }

        p.setTextSize(Math.max(15,w*.045f));
        p.setColor(Color.rgb(210,15,30));
        for(int i=0;i<12;i++) {
            float x=(i*w/12f);
            float y=(frame*5+i*55)%h;
            c.drawText(i%2==0?"0 1 7":"9 4 2",x,y,p);
        }

        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2);
        p.setColor(Color.argb(160,255,0,25));
        c.drawRect(2,2,w-2,h-2,p);
        p.setStyle(Paint.Style.FILL);

        frame++;
        postInvalidateDelayed(45);
    }
}
