"""
FleetTrack Audio Generator
==========================
Run this script on your computer to generate all 270 audio files
(15 questions + 75 options × EN + HI + KN).

STEP 1: Install required library (run once):
    pip install gtts

STEP 2: Run this script:
    python generate_fleettrack_audio.py

STEP 3: A file called  fleettrack_audio_files.zip  will be created.

STEP 4: Extract the ZIP and copy all .mp3 files into:
    fleettrack_fixed/frontend/public/audio/

STEP 5: Restart your server — Kannada options will now be read aloud!
"""

from gtts import gTTS
import os, time, zipfile

OUTPUT_DIR = "fleettrack_audio"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── All 15 questions ────────────────────────────────────────────────────────
QUESTIONS = [
  {'id':'mood',       'en':'How are you feeling today — happy, sad or just okay?',
                      'hi':'आज आप कैसा महसूस कर रहे हैं — खुश, उदास या बस ठीक?',
                      'kn':'ಇಂದು ನೀವು ಹೇಗೆ ಅನಿಸುತ್ತಿದ್ದೀರಿ — ಸಂತೋಷ, ದುಃಖ ಅಥವಾ ಸರಿ?'},
  {'id':'sleep',      'en':'Did you sleep well last night or were you up late?',
                      'hi':'क्या आप कल रात अच्छे से सोए या देर तक जागते रहे?',
                      'kn':'ನೀವು ನಿನ್ನೆ ರಾತ್ರಿ ಚೆನ್ನಾಗಿ ನಿದ್ರೆ ಮಾಡಿದ್ದೀರಾ ಅಥವಾ ತಡವಾಗಿ ಎದ್ದಿದ್ದೀರಾ?'},
  {'id':'health',     'en':'Do you have any fever, headache or body pain right now?',
                      'hi':'क्या अभी आपको बुखार, सिरदर्द या शरीर में दर्द है?',
                      'kn':'ಈಗ ನಿಮಗೆ ಜ್ವರ, ತಲೆನೋವು ಅಥವಾ ದೇಹ ನೋವು ಇದೆಯೇ?'},
  {'id':'freshup',    'en':'Did you brush, wash your face and freshen up before coming today?',
                      'hi':'क्या आज आने से पहले आपने ब्रश किया, मुँह धोया और तैयार हुए?',
                      'kn':'ಇಂದು ಬರುವ ಮೊದಲು ನೀವು ಬ್ರಷ್ ಮಾಡಿ, ಮುಖ ತೊಳೆದು ತಾಜಾ ಆದಿರಾ?'},
  {'id':'food',       'en':'Did you eat something and drink water before leaving home?',
                      'hi':'क्या आप घर से निकलने से पहले कुछ खाए और पानी पिया?',
                      'kn':'ಮನೆ ಬಿಡುವ ಮೊದಲು ನೀವು ಏನಾದರೂ ತಿಂದಿರಾ ಮತ್ತು ನೀರು ಕುಡಿದಿರಾ?'},
  {'id':'footwear',   'en':'Are you wearing proper shoes today — not slippers or bare feet?',
                      'hi':'क्या आज आपने सही जूते पहने हैं — चप्पल या नंगे पैर नहीं?',
                      'kn':'ಇಂದು ನೀವು ಸರಿಯಾದ ಶೂ ಧರಿಸಿದ್ದೀರಾ — ಚಪ್ಪಲ್ ಅಥವಾ ಬರಿ ಕಾಲು ಅಲ್ಲ?'},
  {'id':'eyesight',   'en':'Can you see the road, signs and people clearly today?',
                      'hi':'क्या आज आप सड़क, संकेत और लोगों को स्पष्ट रूप से देख सकते हैं?',
                      'kn':'ಇಂದು ನೀವು ರಸ್ತೆ, ಚಿಹ್ನೆಗಳು ಮತ್ತು ಜನರನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ನೋಡಬಲ್ಲಿರಾ?'},
  {'id':'glasses',    'en':'If you need glasses to see — do you have them with you right now?',
                      'hi':'अगर आपको देखने के लिए चश्मा चाहिए — क्या वो अभी आपके पास है?',
                      'kn':'ನೋಡಲು ಕನ್ನಡಕ ಬೇಕಾದರೆ — ಅದು ಈಗ ನಿಮ್ಮ ಬಳಿ ಇದೆಯೇ?'},
  {'id':'family',     'en':'Did you leave home peacefully today — no fight or big problem with family?',
                      'hi':'क्या आप आज घर से शांति से निकले — परिवार के साथ कोई झगड़ा या बड़ी समस्या नहीं?',
                      'kn':'ಇಂದು ಶಾಂತವಾಗಿ ಮನೆ ಬಿಟ್ಟಿರಾ — ಕುಟುಂಬದೊಂದಿಗೆ ಜಗಳ ಅಥವಾ ದೊಡ್ಡ ಸಮಸ್ಯೆ ಇಲ್ಲ?'},
  {'id':'medicine',   'en':'If you take any daily medicine — did you take it today?',
                      'hi':'अगर आप कोई रोज़ाना की दवाई लेते हैं — क्या आज ली?',
                      'kn':'ನೀವು ಯಾವುದಾದರೂ ದೈನಂದಿನ ಔಷಧ ತೆಗೆದುಕೊಂಡರೆ — ಇಂದು ತೆಗೆದುಕೊಂಡಿರಾ?'},
  {'id':'weather',    'en':'Is the weather very hot, cold or rainy today — and are you ready for it?',
                      'hi':'क्या आज मौसम बहुत गर्म, ठंडा या बरसाती है — और क्या आप तैयार हैं?',
                      'kn':'ಇಂದು ಹವಾಮಾನ ತುಂಬಾ ಬಿಸಿ, ತಣ್ಣ ಅಥವಾ ಮಳೆ ಇದೆಯೇ — ಮತ್ತು ಸಿದ್ಧರಿದ್ದೀರಾ?'},
  {'id':'belongings', 'en':'Do you have everything you need today — ID, phone, keys and water?',
                      'hi':'क्या आपके पास आज सब कुछ है — ID, फोन, चाबी और पानी?',
                      'kn':'ಇಂದು ನಿಮಗೆ ಬೇಕಾದ ಎಲ್ಲ ಇದೆಯೇ — ID, ಫೋನ್, ಕೀ ಮತ್ತು ನೀರು?'},
  {'id':'uniform',    'en':'Are you wearing proper uniform today?',
                      'hi':'क्या आज आप सही वर्दी पहने हुए हैं?',
                      'kn':'ಇಂದು ನೀವು ಸರಿಯಾದ ಯೂನಿಫಾರ್ಮ್ ಧರಿಸಿದ್ದೀರಾ?'},
  {'id':'energy',     'en':'Are you ready to work, or are you too tired?',
                      'hi':'क्या आप काम के लिए तैयार हैं, या बहुत थके हुए हैं?',
                      'kn':'ನೀವು ಕೆಲಸಕ್ಕೆ ಸಿದ್ಧರಿದ್ದೀರಾ, ಅಥವಾ ತುಂಬಾ ದಣಿದಿದ್ದೀರಾ?'},
  {'id':'readiness',  'en':'Thinking about everything today — do you feel safe and ready to drive?',
                      'hi':'आज सब कुछ सोचते हुए — क्या आप सुरक्षित और ड्राइव करने के लिए तैयार महसूस करते हैं?',
                      'kn':'ಇಂದು ಎಲ್ಲ ಯೋಚಿಸಿ — ನೀವು ಸುರಕ್ಷಿತ ಮತ್ತು ಚಾಲನೆಗೆ ಸಿದ್ಧ ಅನಿಸುತ್ತಿದೆಯೇ?'},
]

# ── All 75 options (15 questions × 5 options) ───────────────────────────────
OPTIONS = [
  {'id':'mood','opts':[
    {'n':1,'en':'Very happy, good mood today',         'hi':'बहुत खुश, आज मूड अच्छा है',             'kn':'ತುಂಬಾ ಸಂತೋಷ, ಇಂದು ಒಳ್ಳೆಯ ಮನಸ್ಥಿತಿ'},
    {'n':2,'en':'Feeling okay and normal',              'hi':'ठीक और सामान्य महसूस हो रहा है',         'kn':'ಸರಿ ಮತ್ತು ಸಾಮಾನ್ಯ ಅನಿಸುತ್ತಿದೆ'},
    {'n':3,'en':'Not happy not sad, just blank',        'hi':'न खुश न उदास, बस खाली सा',               'kn':'ಸಂತೋಷ ಇಲ್ಲ, ದುಃಖ ಇಲ್ಲ, ಖಾಲಿ ಅನಿಸುತ್ತೆ'},
    {'n':4,'en':'Feeling a bit low and dull',           'hi':'थोड़ा उदास और सुस्त महसूस हो रहा है',    'kn':'ಸ್ವಲ್ಪ ಕಡಿಮೆ ಮತ್ತು ಮಂದ ಅನಿಸುತ್ತಿದೆ'},
    {'n':5,'en':'Very sad or upset today',              'hi':'आज बहुत दुखी या परेशान हूँ',             'kn':'ಇಂದು ತುಂಬಾ ದುಃಖ ಅಥವಾ ಅಸ್ವಸ್ಥ ಅನಿಸುತ್ತಿದೆ'},
  ]},
  {'id':'sleep','opts':[
    {'n':1,'en':'Slept well, 7 hours or more',          'hi':'अच्छी नींद, 7 घंटे या अधिक',             'kn':'ಚೆನ್ನಾಗಿ ನಿದ್ರೆ, 7 ಗಂಟೆ ಅಥವಾ ಹೆಚ್ಚು'},
    {'n':2,'en':'Slept around 5 to 6 hours, okay',      'hi':'लगभग 5 से 6 घंटे सोया, ठीक है',          'kn':'ಸುಮಾರು 5 ರಿಂದ 6 ಗಂಟೆ ನಿದ್ರೆ, ಸರಿ'},
    {'n':3,'en':'Was on phone late, only 3 to 4 hours', 'hi':'देर तक फोन पर था, केवल 3 से 4 घंटे',    'kn':'ತಡವಾಗಿ ಫೋನ್ ಮಾಡಿದ್ದೆ, ಕೇವಲ 3 ರಿಂದ 4 ಗಂಟೆ'},
    {'n':4,'en':'Could not sleep, too much on my mind', 'hi':'नींद नहीं आई, मन में बहुत कुछ था',       'kn':'ನಿದ್ರೆ ಬರಲಿಲ್ಲ, ಮನಸ್ಸಿನಲ್ಲಿ ತುಂಬಾ ಇತ್ತು'},
    {'n':5,'en':'Barely slept, feeling very tired now', 'hi':'बहुत कम सोया, अभी बहुत थका हुआ हूँ',   'kn':'ಬಹುತೇಕ ನಿದ್ರೆ ಇಲ್ಲ, ಈಗ ತುಂಬಾ ದಣಿವು'},
  ]},
  {'id':'health','opts':[
    {'n':1,'en':'No, body feels strong and fine',       'hi':'नहीं, शरीर मजबूत और ठीक है',             'kn':'ಇಲ್ಲ, ದೇಹ ಗಟ್ಟಿ ಮತ್ತು ಸರಿ ಅನಿಸುತ್ತಿದೆ'},
    {'n':2,'en':'No pain, feeling fine',                'hi':'कोई दर्द नहीं, ठीक हूँ',                  'kn':'ನೋವಿಲ್ಲ, ಸರಿ ಅನಿಸುತ್ತಿದೆ'},
    {'n':3,'en':'Small headache but manageable',        'hi':'हल्का सिरदर्द पर संभाल सकता हूँ',        'kn':'ಸ್ವಲ್ಪ ತಲೆನೋವು, ಆದರೆ ನಿಭಾಯಿಸಬಲ್ಲೆ'},
    {'n':4,'en':'Yes, head or body is paining',         'hi':'हाँ, सिर या शरीर में दर्द है',             'kn':'ಹೌದು, ತಲೆ ಅಥವಾ ದೇಹ ನೋವಾಗುತ್ತಿದೆ'},
    {'n':5,'en':'Yes, I have fever or feel very sick',  'hi':'हाँ, बुखार है या बहुत बीमार हूँ',         'kn':'ಹೌದು, ಜ್ವರ ಇದೆ ಅಥವಾ ತುಂಬಾ ಅನಾರೋಗ್ಯ'},
  ]},
  {'id':'freshup','opts':[
    {'n':1,'en':'Yes, had a full bath and freshened up','hi':'हाँ, पूरे नहाए और तैयार हुए',             'kn':'ಹೌದು, ಸ್ನಾನ ಮಾಡಿ ತಾಜಾ ಆಗಿದ್ದೇನೆ'},
    {'n':2,'en':'Washed face and brushed teeth',        'hi':'चेहरा धोया और ब्रश किया',                 'kn':'ಮುಖ ತೊಳೆದು ಬ್ರಷ್ ಮಾಡಿದ್ದೇನೆ'},
    {'n':3,'en':'Quick wash only, was in a rush',       'hi':'जल्दी से धोया, जल्दी में था',             'kn':'ತ್ವರಿತ ತೊಳೆದೆ, ಅವಸರದಲ್ಲಿದ್ದೆ'},
    {'n':4,'en':'Only splashed water on face',          'hi':'सिर्फ चेहरे पर पानी छिड़का',               'kn':'ಮುಖಕ್ಕೆ ನೀರು ಚಿಮುಕಿಸಿದ್ದೇನೆ ಮಾತ್ರ'},
    {'n':5,'en':'No, came straight without freshen up', 'hi':'नहीं, सीधे बिना तैयार हुए आया',          'kn':'ಇಲ್ಲ, ತಾಜಾ ಆಗದೆ ನೇರ ಬಂದೆ'},
  ]},
  {'id':'food','opts':[
    {'n':1,'en':'Yes, had a meal and water',            'hi':'हाँ, खाना और पानी लिया',                  'kn':'ಹೌದು, ಊಟ ಮತ್ತು ನೀರು ತೆಗೆದುಕೊಂಡಿದ್ದೇನೆ'},
    {'n':2,'en':'Tea or coffee and a small snack',      'hi':'चाय या कॉफी और थोड़ा नाश्ता',             'kn':'ಚಹಾ ಅಥವಾ ಕಾಫಿ ಮತ್ತು ಸ್ವಲ್ಪ ತಿನಿಸು'},
    {'n':3,'en':'Only water, no food',                  'hi':'केवल पानी, खाना नहीं',                     'kn':'ನೀರು ಮಾತ್ರ ಕುಡಿದೆ, ಊಟ ಮಾಡಿಲ್ಲ'},
    {'n':4,'en':'Had food but forgot to drink water',   'hi':'खाना खाया पर पानी पीना भूल गया',          'kn':'ಊಟ ಮಾಡಿದೆ, ಆದರೆ ನೀರು ಕುಡಿಯಲು ಮರೆತೆ'},
    {'n':5,'en':'Nothing, left on empty stomach',       'hi':'कुछ नहीं, खाली पेट निकला',                'kn':'ಏನೂ ಇಲ್ಲ, ಖಾಲಿ ಹೊಟ್ಟೆಯಲ್ಲಿ ಹೊರಟೆ'},
  ]},
  {'id':'footwear','opts':[
    {'n':1,'en':'Yes, proper closed shoes',             'hi':'हाँ, सही बंद जूते',                        'kn':'ಹೌದು, ಸರಿಯಾದ ಮುಚ್ಚಿದ ಶೂ'},
    {'n':2,'en':'Sandals with straps',                  'hi':'पट्टी वाली सैंडल',                         'kn':'ಸ್ಯಾಂಡಲ್, ಪಟ್ಟಿ ಇರುವ'},
    {'n':3,'en':'Old worn shoes, not great',            'hi':'पुराने घिसे जूते, ठीक नहीं',               'kn':'ಹಳೆಯ ಸವೆದ ಶೂ, ಉತ್ತಮ ಅಲ್ಲ'},
    {'n':4,'en':'Slippers, not safe for driving',       'hi':'चप्पल, ड्राइविंग के लिए सुरक्षित नहीं',   'kn':'ಚಪ್ಪಲ್, ಚಾಲನೆಗೆ ಸುರಕ್ಷಿತ ಅಲ್ಲ'},
    {'n':5,'en':'No proper footwear at all',            'hi':'कोई सही जूते नहीं',                        'kn':'ಸರಿಯಾದ ಪಾದರಕ್ಷೆ ಏನೂ ಇಲ್ಲ'},
  ]},
  {'id':'eyesight','opts':[
    {'n':1,'en':'Yes, everything is very clear',        'hi':'हाँ, सब कुछ बहुत स्पष्ट है',              'kn':'ಹೌದು, ಎಲ್ಲ ತುಂಬಾ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಿಸುತ್ತಿದೆ'},
    {'n':2,'en':'Yes, eyesight is fine today',          'hi':'हाँ, आज दृष्टि ठीक है',                    'kn':'ಹೌದು, ಇಂದು ದೃಷ್ಟಿ ಸರಿ ಇದೆ'},
    {'n':3,'en':'A bit blurry but managing',            'hi':'थोड़ा धुंधला पर संभाल रहा हूँ',            'kn':'ಸ್ವಲ್ಪ ಮಸುಕು, ಆದರೆ ನಿಭಾಯಿಸುತ್ತಿದ್ದೇನೆ'},
    {'n':4,'en':'Eyes are tired, itchy or watery',      'hi':'आँखें थकी, खुजली या पानी आ रहा है',       'kn':'ಕಣ್ಣುಗಳು ದಣಿದ, ತುರಿಕೆ ಅಥವಾ ನೀರಾಗಿವೆ'},
    {'n':5,'en':'No, very blurry or forgot glasses',    'hi':'नहीं, बहुत धुंधला या चश्मा भूल गया',      'kn':'ಇಲ್ಲ, ತುಂಬಾ ಮಸುಕು ಅಥವಾ ಕನ್ನಡಕ ಮರೆತೆ'},
  ]},
  {'id':'glasses','opts':[
    {'n':1,'en':'Yes, wearing them now',                'hi':'हाँ, अभी पहने हुए हूँ',                    'kn':'ಹೌದು, ಈಗ ಧರಿಸಿದ್ದೇನೆ'},
    {'n':2,'en':'I do not need glasses, eyes are fine', 'hi':'मुझे चश्मा नहीं चाहिए, आँखें ठीक हैं',   'kn':'ನನಗೆ ಕನ್ನಡಕ ಬೇಕಿಲ್ಲ, ಕಣ್ಣುಗಳು ಸರಿ ಇವೆ'},
    {'n':3,'en':'In my bag, will put them on',          'hi':'बैग में है, पहन लूँगा',                    'kn':'ಬ್ಯಾಗ್‌ನಲ್ಲಿ ಇದೆ, ಧರಿಸುತ್ತೇನೆ'},
    {'n':4,'en':'Left them at home',                    'hi':'घर पर भूल गया',                            'kn':'ಮನೆಯಲ್ಲಿ ಮರೆತೆ'},
    {'n':5,'en':'No glasses and cannot see without them','hi':'चश्मा नहीं और बिना उसके दिखता नहीं',    'kn':'ಕನ್ನಡಕ ಇಲ್ಲ, ಮತ್ತು ಇಲ್ಲದೆ ಕಾಣಿಸುವುದಿಲ್ಲ'},
  ]},
  {'id':'family','opts':[
    {'n':1,'en':'Yes, left happy and peacefully',       'hi':'हाँ, खुशी से और शांति से निकला',           'kn':'ಹೌದು, ಸಂತೋಷ ಮತ್ತು ಶಾಂತಿಯಿಂದ ಹೊರಟೆ'},
    {'n':2,'en':'All fine, normal morning at home',     'hi':'सब ठीक, घर में सामान्य सुबह',              'kn':'ಎಲ್ಲ ಸರಿ, ಮನೆಯಲ್ಲಿ ಸಾಮಾನ್ಯ ಬೆಳಗ್ಗೆ'},
    {'n':3,'en':'Small argument but resolved',          'hi':'थोड़ी बहस पर सुलझ गई',                     'kn':'ಸ್ವಲ್ಪ ವಾದ, ಆದರೆ ಬಗೆಹರಿಸಲಾಗಿದೆ'},
    {'n':4,'en':'Had a fight, still feeling upset',     'hi':'झगड़ा हुआ, अभी भी परेशान हूँ',             'kn':'ಜಗಳ ಆಯ್ತು, ಇನ್ನೂ ಅಸ್ವಸ್ಥ ಅನಿಸುತ್ತಿದೆ'},
    {'n':5,'en':'Big problem at home, very troubled',   'hi':'घर में बड़ी समस्या, बहुत परेशान',          'kn':'ಮನೆಯಲ್ಲಿ ದೊಡ್ಡ ಸಮಸ್ಯೆ, ತುಂಬಾ ತೊಂದರೆ'},
  ]},
  {'id':'medicine','opts':[
    {'n':1,'en':'Yes, took it on time',                 'hi':'हाँ, समय पर लिया',                         'kn':'ಹೌದು, ಸಮಯಕ್ಕೆ ತೆಗೆದುಕೊಂಡೆ'},
    {'n':2,'en':'I do not take any medicine, I am fine','hi':'मैं कोई दवाई नहीं लेता, ठीक हूँ',        'kn':'ನಾನು ಯಾವ ಔಷಧ ತೆಗೆದುಕೊಳ್ಳುವುದಿಲ್ಲ, ಸರಿ ಇದ್ದೇನೆ'},
    {'n':3,'en':'Took it late but took it',             'hi':'देर से लिया पर लिया',                      'kn':'ತಡವಾಗಿ ತೆಗೆದುಕೊಂಡೆ, ಆದರೆ ತೆಗೆದುಕೊಂಡೆ'},
    {'n':4,'en':'Forgot and feeling a difference',      'hi':'भूल गया और अंतर महसूस हो रहा है',         'kn':'ಮರೆತೆ, ಮತ್ತು ವ್ಯತ್ಯಾಸ ಅನಿಸುತ್ತಿದೆ'},
    {'n':5,'en':'Did not take it and really needed it', 'hi':'नहीं लिया और मुझे सच में जरूरी था',       'kn':'ತೆಗೆದುಕೊಳ್ಳಲಿಲ್ಲ, ಮತ್ತು ನನಗೆ ನಿಜಕ್ಕೂ ಬೇಕಿತ್ತು'},
  ]},
  {'id':'weather','opts':[
    {'n':1,'en':'Weather is normal, no special need',   'hi':'मौसम सामान्य है, कोई खास जरूरत नहीं',     'kn':'ಹವಾಮಾನ ಸಾಮಾನ್ಯ, ವಿಶೇಷ ಅಗತ್ಯ ಇಲ್ಲ'},
    {'n':2,'en':'Cold today, I have a jacket',          'hi':'आज ठंड है, मेरे पास जैकेट है',             'kn':'ಇಂದು ತಣ್ಣ, ನನ್ನ ಬಳಿ ಜಾಕೇಟ್ ಇದೆ'},
    {'n':3,'en':'Raining, I have umbrella or raincoat', 'hi':'बारिश है, मेरे पास छाता या रेनकोट है',    'kn':'ಮಳೆ, ನನ್ನ ಬಳಿ ಛತ್ರಿ ಅಥವಾ ರೇನ್‌ಕೋಟ್ ಇದೆ'},
    {'n':4,'en':'Very sunny, I have sunglasses or cap', 'hi':'बहुत धूप है, मेरे पास धूप का चश्मा है',   'kn':'ತುಂಬಾ ಬಿಸಿಲು, ನನ್ನ ಬಳಿ ಸನ್‌ಗ್ಲಾಸ್ ಅಥವಾ ಟೋಪಿ ಇದೆ'},
    {'n':5,'en':'Bad weather and I am not prepared',    'hi':'बुरा मौसम और मैं तैयार नहीं हूँ',          'kn':'ಕೆಟ್ಟ ಹವಾಮಾನ, ಮತ್ತು ನಾನು ಸಿದ್ಧ ಇಲ್ಲ'},
  ]},
  {'id':'belongings','opts':[
    {'n':1,'en':'Yes, everything is with me',           'hi':'हाँ, सब कुछ मेरे पास है',                  'kn':'ಹೌದು, ಎಲ್ಲ ನನ್ನ ಬಳಿ ಇದೆ'},
    {'n':2,'en':'Most things, nothing major missing',   'hi':'ज्यादातर चीजें हैं, कोई मुख्य चीज नहीं',  'kn':'ಹೆಚ್ಚಿನ ವಸ್ತುಗಳಿವೆ, ಯಾವ ಮುಖ್ಯ ವಸ್ತು ಇಲ್ಲ'},
    {'n':3,'en':'Forgot one small thing, will manage',  'hi':'एक छोटी चीज भूल गया, संभाल लूँगा',        'kn':'ಒಂದು ಸಣ್ಣ ವಸ್ತು ಮರೆತೆ, ನಿಭಾಯಿಸುತ್ತೇನೆ'},
    {'n':4,'en':'Forgot something important like ID',   'hi':'ID जैसी कोई जरूरी चीज भूल गया',          'kn':'ID ಅಥವಾ ಕೀ ನಂತಹ ಮುಖ್ಯ ವಸ್ತು ಮರೆತೆ'},
    {'n':5,'en':'Missing many things today',            'hi':'आज बहुत सी चीजें नहीं हैं',                'kn':'ಇಂದು ಹಲವು ವಸ್ತುಗಳಿಲ್ಲ'},
  ]},
  {'id':'uniform','opts':[
    {'n':1,'en':'Yes, wearing clean proper uniform',    'hi':'हाँ, साफ सही वर्दी पहनी है',               'kn':'ಹೌದು, ಸ್ವಚ್ಛ ಸರಿಯಾದ ಯೂನಿಫಾರ್ಮ್ ಧರಿಸಿದ್ದೇನೆ'},
    {'n':2,'en':'Clean clothes but no uniform, okay',   'hi':'साफ कपड़े हैं, वर्दी नहीं पर ठीक है',     'kn':'ಸ್ವಚ್ಛ ಬಟ್ಟೆ, ಯೂನಿಫಾರ್ಮ್ ಇಲ್ಲ ಆದರೆ ಸರಿ'},
    {'n':3,'en':'Uniform is dirty or not ironed',       'hi':'वर्दी गंदी या प्रेस नहीं है',               'kn':'ಯೂನಿಫಾರ್ಮ್ ಕೊಳಕು ಅಥವಾ ಇಸ್ತ್ರಿ ಇಲ್ಲ'},
    {'n':4,'en':'Wearing casual clothes, not work clothes','hi':'कैजुअल कपड़े पहने हैं, काम के नहीं',  'kn':'ಕ್ಯಾಷ್ಯುಯಲ್ ಬಟ್ಟೆ ಧರಿಸಿದ್ದೇನೆ, ಕೆಲಸದ ಬಟ್ಟೆ ಅಲ್ಲ'},
    {'n':5,'en':'No, wearing whatever I had',           'hi':'नहीं, जो मिला वो पहन लिया',                'kn':'ಇಲ್ಲ, ಏನಿತ್ತೋ ಅದನ್ನು ಧರಿಸಿದ್ದೇನೆ'},
  ]},
  {'id':'energy','opts':[
    {'n':1,'en':'Full energy, feeling very active',     'hi':'पूरी ऊर्जा, बहुत सक्रिय महसूस हो रहा है', 'kn':'ಪೂರ್ಣ ಶಕ್ತಿ, ತುಂಬಾ ಚಟುವಟಿಕೆ ಅನಿಸುತ್ತಿದೆ'},
    {'n':2,'en':'Good energy, ready to work',           'hi':'अच्छी ऊर्जा, काम के लिए तैयार',            'kn':'ಒಳ್ಳೆಯ ಶಕ್ತಿ, ಕೆಲಸಕ್ಕೆ ಸಿದ್ಧ'},
    {'n':3,'en':'Some energy, enough to manage',        'hi':'थोड़ी ऊर्जा, संभालने के लिए काफी',         'kn':'ಸ್ವಲ್ಪ ಶಕ್ತಿ, ನಿಭಾಯಿಸಲು ಸಾಕು'},
    {'n':4,'en':'Very low, feeling weak and slow',      'hi':'बहुत कम, कमजोर और धीमा महसूस हो रहा है',  'kn':'ತುಂಬಾ ಕಡಿಮೆ, ದುರ್ಬಲ ಮತ್ತು ನಿಧಾನ ಅನಿಸುತ್ತಿದೆ'},
    {'n':5,'en':'No energy at all, completely drained', 'hi':'बिल्कुल ऊर्जा नहीं, पूरी तरह थका हूँ',   'kn':'ಶಕ್ತಿ ಇಲ್ಲ, ಸಂಪೂರ್ಣ ಖಾಲಿ'},
  ]},
  {'id':'readiness','opts':[
    {'n':1,'en':'Yes, completely ready and safe',       'hi':'हाँ, पूरी तरह तैयार और सुरक्षित',          'kn':'ಹೌದು, ಸಂಪೂರ್ಣ ಸಿದ್ಧ ಮತ್ತು ಸುರಕ್ಷಿತ'},
    {'n':2,'en':'Yes, feeling ready to start',          'hi':'हाँ, शुरू करने के लिए तैयार हूँ',          'kn':'ಹೌದು, ಪ್ರಾರಂಭಿಸಲು ಸಿದ್ಧ ಅನಿಸುತ್ತಿದೆ'},
    {'n':3,'en':'I think so, will do my best',          'hi':'मुझे लगता है हाँ, अपना सर्वश्रेष्ठ करूँगा','kn':'ಅನಿಸುತ್ತಿದೆ, ಅತ್ಯುತ್ತಮ ಪ್ರಯತ್ನ ಮಾಡುವೆ'},
    {'n':4,'en':'Not sure, something does not feel right','hi':'पक्का नहीं, कुछ ठीक नहीं लग रहा',     'kn':'ಖಚಿತ ಇಲ್ಲ, ಏನೋ ಸರಿ ಅನಿಸುತ್ತಿಲ್ಲ'},
    {'n':5,'en':'No, driving does not feel safe today', 'hi':'नहीं, आज ड्राइविंग सुरक्षित नहीं लगती',  'kn':'ಇಲ್ಲ, ಇಂದು ಚಾಲನೆ ಸುರಕ್ಷಿತ ಅನಿಸುತ್ತಿಲ್ಲ'},
  ]},
]

LANGS = [('en','en'), ('hi','hi'), ('kn','kn')]
total, failed = 0, 0

print("=" * 55)
print("  FleetTrack Audio Generator")
print("  Generating 270 MP3 files (questions + options)")
print("=" * 55)

# Generate question files
print("\n[1/2] Generating QUESTION audio files (45 files)...")
for q in QUESTIONS:
    for lang_key, tts_lang in LANGS:
        fname = f"{OUTPUT_DIR}/{q['id']}_{lang_key}.mp3"
        try:
            tts = gTTS(text=q[lang_key], lang=tts_lang, slow=False)
            tts.save(fname)
            print(f"  ✅  {q['id']}_{lang_key}.mp3")
            total += 1
        except Exception as e:
            print(f"  ❌  {q['id']}_{lang_key}.mp3  →  {e}")
            failed += 1
        time.sleep(0.35)

# Generate option files
print(f"\n[2/2] Generating OPTION audio files (225 files)...")
for q in OPTIONS:
    for opt in q['opts']:
        for lang_key, tts_lang in LANGS:
            fname = f"{OUTPUT_DIR}/{q['id']}_opt{opt['n']}_{lang_key}.mp3"
            try:
                tts = gTTS(text=opt[lang_key], lang=tts_lang, slow=False)
                tts.save(fname)
                print(f"  ✅  {q['id']}_opt{opt['n']}_{lang_key}.mp3")
                total += 1
            except Exception as e:
                print(f"  ❌  {q['id']}_opt{opt['n']}_{lang_key}.mp3  →  {e}")
                failed += 1
            time.sleep(0.35)

# Zip everything up
print(f"\nPackaging into ZIP...")
zip_name = "fleettrack_audio_files.zip"
with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
    for f in os.listdir(OUTPUT_DIR):
        if f.endswith('.mp3'):
            zf.write(os.path.join(OUTPUT_DIR, f), f"audio/{f}")

print(f"\n{'=' * 55}")
print(f"  Done!  {total} files generated,  {failed} failed.")
print(f"  ZIP saved as:  {zip_name}")
print(f"{'=' * 55}")
print("""
NEXT STEPS:
  1. Extract  fleettrack_audio_files.zip
  2. Copy all .mp3 files into:
     fleettrack_fixed/frontend/public/audio/
  3. Restart your server
  4. Kannada options will now be read aloud! ✅
""")
