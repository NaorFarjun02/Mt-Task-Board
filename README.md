# ניהול משימות אישיות — Mt Task Board

אפליקציית דסקטופ לניהול משימות אישיות. נכתבה ב-Python עם Qt (PySide6) — ווידג'טים
נטיביים, בלי דפדפן ובלי מנוע web. הנתונים נשמרים במסד SQLite מקומי על המחשב.

![המסך הראשי](assets/icon.png)

## מה יש בפנים

- **מסך נעילה** עם קוד ייעודי שנשמר בטבלת `settings`
- **בורד** בשלוש עמודות — פתוחות, בתהליך, סגורות — עם גרירה בין העמודות
- שבעה סטטוסים: דחוף, חשוב, פתוח, בתהליך, תקוע, בוצע, בוטל
- **היסטוריה** של משימות סגורות, עם חיפוש חופשי ומיון לפי סטטוס / תאריך פתיחה / תאריך סגירה
- **ייצוא לאקסל** כגיליון מימין לשמאל, ו**גיבוי SQL** מלא
- מצב בהיר ומצב כהה
- גיבוי אוטומטי של מסד הנתונים בכל הפעלה (עשרת הגיבויים האחרונים נשמרים)

## הפעלה מהקוד

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m app
```

בלינוקס Qt זקוק לספריות המערכת הבאות:

```bash
sudo apt-get install -y libxcb-cursor0 libxcb-icccm4 libxcb-image0 \
  libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxkbcommon-x11-0 libegl1
```

## בנייה לווינדוס

הבנייה רצה אוטומטית ב-GitHub Actions בכל דחיפה, וקובץ ההתקנה מחכה תחת
**Actions → Build Windows app → Artifacts → `MtTaskBoard-windows`**.

לבנייה מקומית על מחשב Windows:

```bash
pip install -r requirements-dev.txt
pyinstaller taskboard.spec --noconfirm
```

התוצאה היא `dist/MtTaskBoard.exe` — קובץ יחיד, בלי התקנה. הקובץ אינו חתום
דיגיטלית, ולכן SmartScreen יציג אזהרה בהפעלה הראשונה.

## איפה נשמרים הנתונים

| מערכת | מיקום |
| --- | --- |
| Windows | `%APPDATA%\MtTaskBoard\tasks.db` |
| Linux | `~/.local/share/MtTaskBoard/tasks.db` |
| macOS | `~/Library/Application Support/MtTaskBoard/tasks.db` |

הגיבויים יושבים בתת-תיקייה `backups/` לצד הקובץ. המסלול המדויק מוצג בלשונית
**הגדרות**. אפשר לעקוף את המיקום עם משתנה הסביבה `TASKBOARD_DATA_DIR`.

**הקוד ההתחלתי הוא `2468`**, והוא מוצג במסך הנעילה עד שמחליפים אותו בלשונית
הגדרות. הקוד מגן מפני מבט מזדמן — הוא אינו מצפין את מסד הנתונים.

## בדיקות

```bash
xvfb-run -a .venv/bin/python -m pytest tests/ -q
```

הבדיקות מריצות את הווידג'טים האמיתיים בחלון אמיתי, ובודקות את מסד הנתונים
ישירות כדי לוודא שהשינויים באמת נכתבו לקובץ.

## מבנה הפרויקט

```
app/
  models.py      המשימה, שבעת הסטטוסים והדירוג ביניהם
  db.py          סכימה, טעינה ושמירה, גיבויים
  store.py       המצב בזיכרון מעל SQLite, עם כתיבה מיידית
  theme.py       הטוקנים של מערכת העיצוב → QSS
  export.py      ייצוא אקסל וגיבוי SQL
  window.py      החלון, הלשוניות והחלפת ערכת הנושא
  views/         מסך נעילה, בורד, כרטיס, היסטוריה, הגדרות, דיאלוג
assets/          הפונט Frank Ruhl Libre (OFL) והאייקון
tools/           יצירת הפונטים הסטטיים והאייקון
design/          קובץ העיצוב המקורי, כהפניה ויזואלית בלבד
```

`design/TaskBoard.reference.html` הוא העיצוב המקורי מ-Claude Design. הוא אינו חלק
מהאפליקציה ואינו נטען על ידה — הוא שמור כהפניה לעיצוב בלבד.

## רישיונות

הפונט Frank Ruhl Libre מופץ תחת SIL Open Font License — ראו `assets/OFL.txt`.
