# WAFA Assets Part 07 — الشبكة المحلية وأنظمة المباراة وهيكل Android

يحتوي هذا الجزء على:
- **الشبكة المحلية (`Systems/lan_hotspot_netcode.py`):** إدارة غرف حتى 50 لاعبًا عبر Wi-Fi Hotspot بدون إنترنت، واكتشاف المضيف محليًا.
- **حالة المباراة (`Systems/match_state_machine.py`):** التحقق من الدائرة الآمنة وحساب الضرر وحالات الفوز والخسارة.
- **هيكل Android (`Android_App_Scaffold/app/src/main/AndroidManifest.xml`):** ضبط الاتجاه الأفقي `sensorLandscape` ومتطلبات OpenGL ES 3.0 والشبكة المحلية.
