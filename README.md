# Persian Humanizer | بازنویسی طبیعی فارسی

اسکیل `humanizer-fa` متن موجود را برای مخاطب فارسی‌زبان ایران ویرایش می‌کند. در متن رسمی، محاوره‌ای، فنی و علمی جنس ویرایش را از خود متن و مخاطب می‌گیرد.

این پروژه فورک رسمی Humanizer است و بازنویسی فارسی را با قواعد لحن، جمله‌بندی، رسم‌الخط و نمونه‌های فارسی در خود اسکیل تطبیق می‌دهد. [راهنمای نسخهٔ اصلی](README.upstream.md)

مبنای فورک [Humanizer](https://github.com/blader/humanizer) در کامیت `a32f24407364c74c812b43c15926d638bee1e072` است. مجوز MIT و انتساب Siqi Chen در [LICENSE](LICENSE) آمده‌اند.

## نصب در Codex

مخزن را دریافت کنید و پوشهٔ اسکیل را در مسیر اسکیل‌های شخصی Codex کپی کنید.

```bash
git clone https://github.com/mohamadreza-rezaei/persian-humanizer.git
cd persian-humanizer
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R skills/humanizer-fa "${CODEX_HOME:-$HOME/.codex}/skills/"
```

در یک چت Codex، `$humanizer-fa` را فراخوانی کنید و متن را بدهید. اگر نمونه‌ای از سبک خودتان دارید، آن را هم اضافه کنید. برای استفاده در ابزارهای دیگر، پوشهٔ کامل اسکیل را همراه `references/` منتقل کنید.

## نمونه‌ها

- «به منظور خروج از حساب، گزینهٔ Log out را انتخاب نمایید.» ← «برای خروج از حساب، گزینهٔ Log out را انتخاب کنید.»
- «شایان ذکر است که افزایش دما ممکن است زمان واکنش را کاهش دهد.» ← «افزایش دما ممکن است زمان واکنش را کاهش دهد.»
- «مرسی که خبر دادی، منم تا ده دقیقه دیگه می‌رسم.» در چت دوستانه با همین لحن می‌ماند.

## وضعیت ارزیابی

نسخهٔ فعلی برای تست در دسترس است. ۴۸ نمونهٔ تألیفی و روش [مقایسهٔ کور](evals/humanizer-fa/README.md) آماده‌اند. نتیجهٔ داوری مستقل هنوز ثبت نشده و انتشار پایدار به نتیجهٔ مقایسهٔ کور وابسته است.

## منابع

نمونه‌های اسکیل و ارزیابی تألیفی‌اند. منابع زیر برای انتخاب و بررسی قواعد استفاده شده‌اند.

- تشخیص لحن و سبک فارسی. [Persian Writing، MIT برای اسکیل](https://github.com/ali2000hos/persian-writing)
- جمله‌بندی و هم‌آیی طبیعی در فارسی ترجمه‌زده. [persian-skill](https://github.com/Mojtaba-Alehosseini/persian-skill)
- بررسی استثناها و حفظ صدای نویسنده. [farsi-humanizer، MIT](https://github.com/mohandex/farsi-humanizer)
- رسم‌الخط و نمونه‌های کاربرد واژگان. [دستور خط فرهنگستان](https://motamem.org/wp-content/uploads/2025/10/Dastour-e-Khat-1402.pdf) · [Hazm](https://github.com/roshan-research/hazm)
- بررسی صورت‌های گفتاری در بافت. [iPerUDT، CC0](https://github.com/royakabiri/iPerUDT) · [پژوهش پیکرهٔ رسمی–محاوره‌ای](https://arxiv.org/abs/2308.05336)
