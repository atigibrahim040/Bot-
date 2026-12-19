# Bot- (SMITH rebuild)

- `main` = كود فقط
- `state` = حالة البوت (videos.json, pending.json) — يديرها البوت عبر GitHub API
- الفيديوهات = `file_id` فقط (صفر تخزين)
- الميني-آب = `docs/` على GitHub Pages، يرسل الكود عبر `sendData` (التوكن ما يتسرّبش)

## الأسرار (Settings → Secrets → Actions)
API_ID · API_HASH · BOT_TOKEN · ADMIN_ID · SESSION_SECRET (Lhosayn2079) · GH_PAT · MINIAPP_URL · FORCE_SMS (اختياري) · PROXY (اختياري)

## تشغيل
Actions → bot → Run workflow (مرة واحدة). البوت يعيد تشغيل نفسه.
