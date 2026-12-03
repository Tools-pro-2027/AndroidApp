#!/data/data/com.termux/files/usr/bin/bash
set -e

WORK_DIR="$HOME/WAFA_Project"
DEST_RELEASE="/sdcard/Download/WAFA_Release"
cd "$WORK_DIR"

echo "=== أحجام الملفات والمجلدات الحالية ==="
du -sh "$WORK_DIR"
ls -lh "$DEST_RELEASE/WAFA_Game_Complete.zip" "$DEST_RELEASE/WAFA_Full_Project_AllParts.zip" /sdcard/Download/WAFA_Full_Project_AllParts.zip 2>/dev/null || true

cat << 'GITIGNORE' > "$WORK_DIR/.gitignore"
__pycache__/
*.pyc
*.pyo
*.zip
*.bak
GITIGNORE

if [ ! -d "$WORK_DIR/.git" ]; then
    git init
    git branch -M main
fi

git add .
if ! git diff --cached --quiet; then
    git commit -m "WAFA Complete Build: 30 players max, 2000-bone full weight, Erangel & Grid Arena maps"
else
    echo "[INFO] لا توجد تغييرات جديدة غير ملتقطة في Git."
fi

git status -s
echo "=== جاهز للرفع إلى المستودع البعيد (GitHub / GitLab) ==="
echo "استخدم الأوامر التالية بعد وضع رابط المستودع الخاص بك:"
echo "git remote add origin <REMOTE_GIT_URL>"
echo "git push -u origin main"
