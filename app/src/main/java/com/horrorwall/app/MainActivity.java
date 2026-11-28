package com.horrorwall.app;

import android.app.*;
import android.app.WallpaperManager;
import android.content.*;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.*;
import org.json.JSONObject;
import java.io.*;
import java.net.*;

public class MainActivity extends Activity {

    LinearLayout root;
    TextView status;
    static final int PICK=100;
    static final String REPO=
        "https://github.com/Tools-pro-2027/AndroidApp";

    int red=Color.rgb(220,0,25);
    int white=Color.WHITE;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);

        ScrollView scroll=new ScrollView(this);
        root=new LinearLayout(this);
        root.setOrientation(1);
        root.setPadding(20,20,20,35);

        GradientDrawable bg=new GradientDrawable(
            GradientDrawable.Orientation.TL_BR,
            new int[]{Color.rgb(5,3,8),Color.rgb(25,3,9),
                      Color.rgb(4,3,7)});
        root.setBackground(bg);

        scroll.addView(root);
        setContentView(scroll);

        header();

        HorrorFaceView face=new HorrorFaceView(this);
        LinearLayout.LayoutParams fp=
            new LinearLayout.LayoutParams(-1,390);
        fp.setMargins(0,15,0,15);
        root.addView(face,fp);

        TextView tagline=text("LIVE WALLPAPER ENGINE",18,red);
        tagline.setGravity(Gravity.CENTER);
        root.addView(tagline);

        TextView desc=text(
            "DREAM • FEAR • SURVIVE",13,Color.LTGRAY);
        desc.setGravity(Gravity.CENTER);
        root.addView(desc);

        // التعديل هنا: ضفنا v في الـ lambda
        addButton("▶   تشغيل الخلفية المرعبة", this::preview);
        addButton("▣   مكتبة الخلفيات", v->library());
        addButton("＋   استيراد ملف HORRORWALL", v->importFile(v)); 
        addButton("↻   التحديثات الجديدة", v->checkUpdates());
        addButton("⚙   الإعدادات", v->settings());
        addButton("ⓘ   حول التطبيق", v->about(v)); 

        status=text("HORROR WALL  •  VERSION 1.0.0",
                    12,Color.LTGRAY);
        status.setGravity(Gravity.CENTER);
        status.setPadding(0,25,0,10);
        root.addView(status);

        TextView footer=text(
            "DEVELOPED BY ABDULLAH WAFA",14,red);
        footer.setGravity(Gravity.CENTER);
        root.addView(footer);
    }

    void header() {
        TextView title=text("HORROR WALL",36,red);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setGravity(Gravity.CENTER);
        root.addView(title);

        TextView sub=text("THE DARKNESS IS ALIVE",11,white);
        sub.setGravity(Gravity.CENTER);
        root.addView(sub);
    }

    TextView text(String s,int size,int color) {
        TextView t=new TextView(this);
        t.setText(s);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER_VERTICAL);
        return t;
    }

    void addButton(String label,View.OnClickListener click) {
        Button b=new Button(this);
        b.setText(label);
        b.setTextColor(white);
        b.setTextSize(15);
        b.setAllCaps(false);

        GradientDrawable shape=new GradientDrawable();
        shape.setColor(Color.rgb(25,5,10));
        shape.setCornerRadius(22);
        shape.setStroke(2,red);
        b.setBackground(shape);

        LinearLayout.LayoutParams lp=
            new LinearLayout.LayoutParams(-1,62);
        lp.setMargins(0,9,0,9);
        root.addView(b,lp);

        b.setOnClickListener(click);

        b.setOnTouchListener((v,e)->{
            if(e.getAction()==MotionEvent.ACTION_DOWN)
                v.animate().scaleX(.97f).scaleY(.97f)
                 .setDuration(90).start();
            if(e.getAction()==MotionEvent.ACTION_UP ||
               e.getAction()==MotionEvent.ACTION_CANCEL)
                v.animate().scaleX(1f).scaleY(1f)
                 .setDuration(100).start();
            return false;
        });
    }

    void preview(View v) {
        try {
            Intent i=new Intent(
                WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER);
            i.putExtra(
                WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT,
                new ComponentName(this,HorrorWallpaperService.class));
            startActivity(i);
        } catch(Exception e) {
            message("تعذر فتح معاينة الخلفية");
        }
    }

    void importFile(View v) {
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.setType("*/*");
        i.addCategory(Intent.CATEGORY_OPENABLE);
        startActivityForResult(i,PICK);
    }

    @Override
    protected void onActivityResult(int r,int result,Intent data) {
        super.onActivityResult(r,result,data);

        if(r==PICK && result==RESULT_OK && data!=null) {
            Uri uri=data.getData();
            if(uri==null) return;

            try {
                InputStream in=getContentResolver()
                    .openInputStream(uri);

                File outFile=new File(
                    getFilesDir(),"imported.horrorwall");

                FileOutputStream out=
                    new FileOutputStream(outFile);

                byte[] buffer=new byte[8192];
                int n;
                while((n=in.read(buffer))!=-1)
                    out.write(buffer,0,n);

                in.close();
                out.close();

                message("تم حفظ الملف. دعم تفسير صيغة HORRORWALL قيد التطوير.");
            } catch(Exception e) {
                message("فشل استيراد الملف");
            }
        }
    }

    void library() {
        new AlertDialog.Builder(this)
            .setTitle("مكتبة الخلفيات")
            .setMessage("ستظهر هنا الخلفيات التي تستوردها وتضيفها إلى مكتبتك.")
            .setPositiveButton("حسنًا",null)
            .show();
    }

    void settings() {
        String[] items={
            "معاينة الخلفية",
            "معلومات إصدار التطبيق",
            "فتح مستودع GitHub"
        };

        new AlertDialog.Builder(this)
            .setTitle("إعدادات HORROR WALL")
            .setItems(items,(d,n)->{
                if(n==0) preview(null);
                if(n==1) about(null);
                if(n==2) open(REPO);
            }).show();
    }

    void about(View v) {
        new AlertDialog.Builder(this)
            .setTitle("حول HORROR WALL")
            .setMessage(
                "HORROR WALL\n"+
                "Live Wallpaper Engine\n\n"+
                "Version: 1.0.0\n\n"+
                "Developer: Abdullah Wafa\n\n"+
                "مشروع خلفيات رقمية متحركة ومرعبة.\n"+
                "التحديثات والمزايا الجديدة ستُنشر عبر GitHub.")
            .setPositiveButton("إغلاق",null)
            .setNeutralButton("GitHub",(d,n)->open(REPO))
            .show();
    }

    void checkUpdates() {
        status.setText("جاري فحص التحديثات...");
        new Thread(()->{
            try {
                URL url=new URL(
                    "https://api.github.com/repos/Tools-pro-2027/AndroidApp/releases/latest");

                HttpURLConnection con=
                    (HttpURLConnection)url.openConnection();
                con.setRequestProperty("Accept",
                    "application/vnd.github+json");
                con.setConnectTimeout(10000);
                con.setReadTimeout(10000);

                BufferedReader reader=new BufferedReader(
                    new InputStreamReader(con.getInputStream()));

                StringBuilder result=new StringBuilder();
                String line;
                while((line=reader.readLine())!=null)
                    result.append(line);
                reader.close();

                JSONObject json=new JSONObject(result.toString());
                String tag=json.optString("tag_name","");

                runOnUiThread(()->{
                    status.setText("آخر إصدار: "+tag);
                    new AlertDialog.Builder(this)
                        .setTitle("تحديثات HORROR WALL")
                        .setMessage("تم العثور على إصدار منشور: "+tag+
                            "\nافتح صفحة الإصدار للحصول على ملف APK.")
                        .setPositiveButton("فتح التحديثات",
                            (d,n)->open(REPO+"/releases/latest"))
                        .setNegativeButton("إغلاق",null)
                        .show();
                });

                con.disconnect();

            } catch(Exception e) {
                runOnUiThread(()->{
                    status.setText("تعذر الاتصال بخادم التحديثات");
                    message("لا يوجد إصدار منشور أو تعذر الاتصال. يمكنك مراجعة GitHub.");
                });
            }
        }).start();
    }

    void open(String url) {
        try {
            startActivity(new Intent(
                Intent.ACTION_VIEW,Uri.parse(url)));
        } catch(Exception e) {
            message("تعذر فتح الرابط");
        }
    }

    void message(String s) {
        Toast.makeText(this,s,Toast.LENGTH_LONG).show();
    }
}
