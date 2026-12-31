<p align="center">
  <img src="poster.png" alt="سرمد | Sarmad: الاستوديو وكل منتجاته على دومين واحد." width="100%">
</p>

<div dir="rtl">

# سرمد | Sarmad

**الاستوديو وكل منتجاته على دومين واحد.**

<p align="center"><a href="https://www.sarmad.qd.je"><b>www.sarmad.qd.je</b></a></p>

الموقع الرسمي لسرمد: صفحة الاستوديو وكل منتجاته، على دومين واحد.

موقع ثابت بالكامل: HTML وCSS وJavaScript في المتصفح، من غير إطار عمل ومن غير خطوة build محلية. النشر على Firebase Hosting من GitHub Actions مع كل دفعة على `main`.

## الملفات

| الملف | وظيفته |
| --- | --- |
| `404.html` | صفحة الخطأ |
| `CNAME` | الدومين المخصص |
| `anqudni-usage-ar.jpg` | صورة |
| `anqudni-usage-en.jpg` | صورة |
| `anqudni-usage-poster.jpg` | صورة |
| `anqudni.html` | صفحة |
| `banner.png` | صورة |
| `firebase.json` | إعداد الاستضافة والـrewrites |
| `googlec2df2677c632442d.html` | صفحة |
| `hospital.html` | صفحة |
| `how-it-fits.svg` | رسمة بتوضح إزاي الأجزاء بتتركب مع بعض |
| `index.html` | الصفحة الرئيسية: الهيكل والشاشات |

## التشغيل

```bash
python3 -m http.server 8000
```

ده كفاية للصفحات اللي بتفتح من الجذر، لكن المسارات المطلقة (زي `/booklets/assets/`) والـrewrites محتاجة Firebase Hosting:

```bash
npx firebase-tools serve --only hosting
```

الـrewrites: `/injedni` و`/anqudni` → `anqudni.html`، `/learn` و`/learn/**` → `learn.html`، `/tsnet` → `tsnet.html`، `/verify` → `tsnet-verify.html`، `/identity` → `identity/index.html`.

## النشر

كل دفعة على `main` تشغّل `.github/workflows/firebase-hosting.yml`، والخطوات بالترتيب:

1. تسجيل دخول لـGoogle بدون مفتاح محفوظ (Workload Identity Federation).
2. تنزيل ملفات قراءة البطاقة وكشف الوجه (Tesseract وHuman) وتحقّق كل ملف بالـsha256 بتاعه، عشان تتقدّم مع الموقع من غير ما تتجمّع جوّه التطبيق.
3. بناء `public/` من قائمة ملفات مسموحة، وبعدها اختبار يطابق محتواها بالحرف: أي ملف زيادة أو ناقص يوقّف النشر.
4. زرع كتلة كورس تابشارك في `public/index.html` وقت النشر.
5. تشغيل `learn-patch.py` على نسخة `public/learn.html`: استبدالات معدودة بالحرف، وأي نمط مش موجود مرة واحدة بالظبط يوقف البناء.
6. `firebase deploy --only hosting`.

`public/` هي اللي بتتنشر، والأصل في الريبو ما بيتغيّرش: `index.html` و`learn.html` في الريبو هما المصدر، والتعديلات بتتم على النسخة المستضافة بس. والتغيير بيبقى لايف بعد الدفعة بحوالي دقيقة.

## البيانات (Firestore)

المشروع `saemad-8a204`، والمجموعات مقسّمة على أربع نواحي:

| المجموعة | ما فيها |
| --- | --- |
| `users`، `admins`، `restrictions` | الحسابات والصلاحيات |
| `content_courses`، `enroll`، `progress`، `learnSnap` | الكورسات والتسجيل والتقدّم |
| `certs`، `certpub` | الشهادات، والنسخة العامة اللي صفحة التحقق بتقراها |
| `labs`، `aitasks`، `ai_tasks` | المعامل ومهام الذكاء الاصطناعي |
| `orders`، `invoices`، `invoicepub`، `coupons`، `paylinks` | الطلبات والفواتير والكوبونات وروابط الدفع |
| `yaqezPass`، `yaqezProgress` | تقدّم يقظ |
| `ids`، `docs`، `files`، `chunks` | البطاقات والملفات المرفوعة |
| `comments`، `likes`، `reviews`، `qa`، `messages`، `newsletter` | التفاعل والدعم |
| `settings`، `meta` | الإعدادات |

مفتاح Firebase اللي في الصفحات إعداد عميل عام، زي أي تطبيق ويب على Firebase. الحماية في قواعد Firestore، مش في المفتاح.

## العمال (Cloudflare Workers)

| Worker | وظيفته |
| --- | --- |
| `sarmad-bot` · `/anq` | بطاقة انجدني: الإنشاء والتحقق وبيانات المستشفى |
| `sarmad-bot` · `/ai` | المساعد الذكي |
| `sarmad-bot` · `/receipt` | إيصال الدفع |
| `sarmad-bot` · `/og.png` | صورة المشاركة |
| `sarmad-bot` · `/kyc` | التحقق من الهوية |
| `sarmad-pay` · `/v1/checkout` | فتح صفحة الدفع وتأكيد الطلب |

## مشاريع مرتبطة

- [raqeem](https://github.com/khaledahmed34567/raqeem) · [tabshark](https://github.com/khaledahmed34567/tabshark) · [TabShark-Desktop](https://github.com/khaledahmed34567/TabShark-Desktop)

## الصفحات

| المسار | الملف | إيه فيه |
| --- | --- | --- |
| `/` | `index.html` | صفحة الاستوديو: المشاريع، الخدمات، الأسعار، الحساب، بوابة «تم»، والتواصل |
| `/learn` | `learn.html` | سرمد ليرننج: الكورسات والمسارات والمعامل ومهام الذكاء الاصطناعي والتقدّم والشهادات |
| `/tsnet` | `tsnet.html` | كورس «الشبكات من داخل الحزم» من تابشارك، وصفحة تحقّق الشهادات |
| `/injedni` · `/anqudni` | `anqudni.html` | انجدني: تطبيق الطوارئ، تحميل النسخة، وفيديوهات الشرح |
| `/najdetak/` | `najdetak/index.html` | بوابة المستشفيات |
| `/hospital.html` | `hospital.html` | استلام بيانات من المستشفى |
| `/id/` | `id/index.html` | بطاقتي: إنشاء البطاقة الطبية بقراءة صورة البطاقة وكشف الوجه |
| `/verify.html` | `verify.html` | التحقق من بطاقة |
| `/yaqez/` | `yaqez/index.html` | يقظ: فحص الروابط والرسائل، تدريب على كشف النصب، واختبار كلمة السر |
| `/booklets/` | `booklets/index.html` | كتيّبات سرمد: ثمانية كتيّبات بالعربي والإنجليزي كـPDF، مع صفحة تحقّق |
| `/identity/` | `identity/index.html` | هوية سرمد البصرية |
| `/verify` | `tsnet-verify.html` | التحقق من شهادة الكورس بالكود |
| `videos/` | | فيديوهات شرح كل منتج: عربي، إنجليزي، وبدون صوت |
| `assets/` | | أغلفة الكورس، شعارات البريد، وملفات pcap للتدريب |

## الملفات المساندة

| الملف | الوظيفة |
| --- | --- |
| `firebase.json` | إعداد Hosting: الـrewrites والكاش |
| `learn-patch.py` | باتش التقدّم والاشتراك في `/learn`، بيتشغّل وقت النشر |
| `learn-courses.json` | نسخة من مسار الأمن السيبراني والشبكات في ليرننج |
| `payments-client.js` | فتح صفحة الدفع وتأكيد الطلب بعد الرجوع من البوابة |
| `assets/tsnet-certs.json` | كود كل شهادة مع الاسم والكورس والتاريخ، لصفحة التحقق |
| `booklets/manifest.json` | الكتيّبات وإصداراتها وبصمة كل ملف |
| `version.txt` | إصدار الموقع الظاهر على الصفحة |
| `robots.txt`، `sitemap.xml` | لمحركات البحث |
| `404.html` | صفحة الخطأ |

</div>
