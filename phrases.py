"""The spoken answers in 11 languages. Only the words are here: answers.py fills in the names, dates and amounts.

Words like subscription and charge stay in English, as most people say them. English and Hindi were checked first.
The other nine were written by AI and still need to be read by someone who speaks each language.
"""

# kinds: a failed autopay, a low balance, the debit card, SMS alerts, anything else
PHRASES = {
    "en": dict(
        months="January February March April May June July August September October November December", day="{d} {m}", and_=" and ", more="{n} more",
        subs="You pay for {n} subscription{s}, {total} a month: {items}.", no_subs="I found no active subscriptions.",
        rise="{name} went up from {a} to {b}.", no_rise="None of your subscriptions got more expensive.",
        gone="{name} last charged you on {day}, so it looks cancelled.", no_gone="No subscription has stopped charging you.",
        fees="The bank took {total} in charges: {items}.", no_fees="The bank took no charges.", fee="{amount} for {kind} on {day}",
        kinds=("a failed autopay", "a low balance", "the debit card", "SMS alerts", "another charge"),
        other="I can tell you about your subscriptions, price rises, cancelled subscriptions and bank charges. Which one?"),
    "hi": dict(
        months="जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर", day="{d} {m}", and_=" और ", more="{n} और",
        subs="आप {n} subscription के लिए हर महीने {total} देते हैं: {items}।", no_subs="मुझे कोई चालू subscription नहीं मिला।",
        rise="{name} {a} से बढ़कर {b} हो गया।", no_rise="आपके किसी subscription की कीमत नहीं बढ़ी।",
        gone="{name} ने आख़िरी बार {day} को पैसे लिए थे, इसलिए यह बंद लगता है।", no_gone="कोई subscription बंद नहीं हुआ है।",
        fees="बैंक ने कुल {total} के charge लिए: {items}।", no_fees="बैंक ने कोई charge नहीं लिया।", fee="{day} को {kind} के {amount}",
        kinds=("autopay फेल होने", "कम balance", "debit card", "SMS alerts", "दूसरे charge"),
        other="मैं आपके subscription, बढ़ी हुई कीमत, बंद subscription और बैंक charge के बारे में बता सकती हूँ। आप क्या जानना चाहेंगे?"),
    "bn": dict(
        months="জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর", day="{d} {m}", and_=" এবং ", more="আরও {n}টি",
        subs="আপনি {n}টি subscription-এর জন্য মাসে {total} দেন: {items}।", no_subs="কোনো চালু subscription পাওয়া যায়নি।",
        rise="{name} {a} থেকে বেড়ে {b} হয়েছে।", no_rise="আপনার কোনো subscription-এর দাম বাড়েনি।",
        gone="{name} শেষবার {day} টাকা নিয়েছিল, তাই মনে হচ্ছে এটি বন্ধ হয়ে গেছে।", no_gone="কোনো subscription বন্ধ হয়নি।",
        fees="ব্যাঙ্ক মোট {total} charge নিয়েছে: {items}।", no_fees="ব্যাঙ্ক কোনো charge নেয়নি।", fee="{day} {kind} {amount}",
        kinds=("autopay ব্যর্থ হওয়ার জন্য", "কম balance-এর জন্য", "debit card-এর জন্য", "SMS alerts-এর জন্য", "অন্য charge"),
        other="আমি আপনার subscription, দাম বাড়া, বন্ধ subscription আর ব্যাঙ্ক charge সম্পর্কে বলতে পারি। আপনি কোনটা জানতে চান?"),
    "gu": dict(
        months="જાન્યુઆરી ફેબ્રુઆરી માર્ચ એપ્રિલ મે જૂન જુલાઈ ઓગસ્ટ સપ્ટેમ્બર ઓક્ટોબર નવેમ્બર ડિસેમ્બર", day="{d} {m}", and_=" અને ", more="બીજા {n}",
        subs="તમે {n} subscription માટે દર મહિને {total} ચૂકવો છો: {items}.", no_subs="કોઈ ચાલુ subscription મળ્યું નથી.",
        rise="{name} {a} થી વધીને {b} થયું.", no_rise="તમારા કોઈ subscription ની કિંમત વધી નથી.",
        gone="{name} એ છેલ્લે {day} ના રોજ પૈસા લીધા હતા, તેથી તે બંધ લાગે છે.", no_gone="કોઈ subscription બંધ થયું નથી.",
        fees="બેંકે કુલ {total} charge લીધો: {items}.", no_fees="બેંકે કોઈ charge લીધો નથી.", fee="{day} ના રોજ {kind} {amount}",
        kinds=("autopay નિષ્ફળ થવા માટે", "ઓછા balance માટે", "debit card માટે", "SMS alerts માટે", "બીજો charge"),
        other="હું તમને subscription, વધેલી કિંમત, બંધ થયેલા subscription અને બેંક charge વિશે માહિતી આપી શકું છું. તમારે શું જાણવું છે?"),
    "kn": dict(
        months="ಜನವರಿ ಫೆಬ್ರವರಿ ಮಾರ್ಚ್ ಏಪ್ರಿಲ್ ಮೇ ಜೂನ್ ಜುಲೈ ಆಗಸ್ಟ್ ಸೆಪ್ಟೆಂಬರ್ ಅಕ್ಟೋಬರ್ ನವೆಂಬರ್ ಡಿಸೆಂಬರ್", day="{m} {d}", and_=" ಮತ್ತು ", more="ಇನ್ನೂ {n}",
        subs="ನೀವು {n} subscription ಗಾಗಿ ತಿಂಗಳಿಗೆ {total} ಪಾವತಿಸುತ್ತೀರಿ: {items}.", no_subs="ಚಾಲ್ತಿಯಲ್ಲಿರುವ ಯಾವುದೇ subscription ಸಿಗಲಿಲ್ಲ.",
        rise="{name} {a} ರಿಂದ {b} ಗೆ ಏರಿದೆ.", no_rise="ನಿಮ್ಮ ಯಾವುದೇ subscription ಬೆಲೆ ಹೆಚ್ಚಾಗಿಲ್ಲ.",
        gone="{name} ಕೊನೆಯ ಬಾರಿ {day} ರಂದು ಹಣ ತೆಗೆದುಕೊಂಡಿತ್ತು, ಆದ್ದರಿಂದ ಅದು ನಿಂತಂತೆ ಕಾಣುತ್ತದೆ.", no_gone="ಯಾವುದೇ subscription ನಿಂತಿಲ್ಲ.",
        fees="ಬ್ಯಾಂಕ್ ಒಟ್ಟು {total} charge ತೆಗೆದುಕೊಂಡಿದೆ: {items}.", no_fees="ಬ್ಯಾಂಕ್ ಯಾವುದೇ charge ತೆಗೆದುಕೊಂಡಿಲ್ಲ.", fee="{day} ರಂದು {kind} {amount}",
        kinds=("autopay ವಿಫಲವಾದ ಕಾರಣ", "ಕಡಿಮೆ balance ಗಾಗಿ", "debit card ಗಾಗಿ", "SMS alerts ಗಾಗಿ", "ಇತರ charge"),
        other="ನಿಮ್ಮ subscription, ಹೆಚ್ಚಾದ ಬೆಲೆ, ನಿಂತ subscription ಮತ್ತು ಬ್ಯಾಂಕ್ charge ಬಗ್ಗೆ ನಾನು ಹೇಳಬಲ್ಲೆ. ನಿಮಗೆ ಏನು ತಿಳಿಯಬೇಕು?"),
    "ml": dict(
        months="ജനുവരി ഫെബ്രുവരി മാർച്ച് ഏപ്രിൽ മേയ് ജൂൺ ജൂലൈ ഓഗസ്റ്റ് സെപ്റ്റംബർ ഒക്ടോബർ നവംബർ ഡിസംബർ", day="{m} {d}", and_=" പിന്നെ ", more="{n} എണ്ണം കൂടി",
        subs="നിങ്ങൾ {n} subscription-ന് മാസം {total} അടയ്ക്കുന്നു: {items}.", no_subs="നിലവിലുള്ള subscription ഒന്നും കണ്ടെത്തിയില്ല.",
        rise="{name} {a} ൽ നിന്ന് {b} ആയി ഉയർന്നു.", no_rise="നിങ്ങളുടെ ഒരു subscription-നും വില കൂടിയിട്ടില്ല.",
        gone="{name} അവസാനമായി {day}-ന് പണം എടുത്തു, അതിനാൽ അത് നിർത്തിയതായി തോന്നുന്നു.", no_gone="ഒരു subscription-ഉം നിർത്തിയിട്ടില്ല.",
        fees="ബാങ്ക് ആകെ {total} charge എടുത്തു: {items}.", no_fees="ബാങ്ക് ഒരു charge-ഉം എടുത്തിട്ടില്ല.", fee="{day}-ന് {kind} {amount}",
        kinds=("autopay പരാജയപ്പെട്ടതിന്", "കുറഞ്ഞ balance-ന്", "debit card-ന്", "SMS alerts-ന്", "മറ്റൊരു charge"),
        other="നിങ്ങളുടെ subscription, കൂടിയ വില, നിർത്തിയ subscription, ബാങ്ക് charge എന്നിവയെക്കുറിച്ച് എനിക്ക് പറയാം. എന്താണ് അറിയേണ്ടത്?"),
    "mr": dict(
        months="जानेवारी फेब्रुवारी मार्च एप्रिल मे जून जुलै ऑगस्ट सप्टेंबर ऑक्टोबर नोव्हेंबर डिसेंबर", day="{d} {m}", and_=" आणि ", more="आणखी {n}",
        subs="तुम्ही {n} subscription साठी दर महिन्याला {total} देता: {items}.", no_subs="कोणतेही चालू subscription सापडले नाही.",
        rise="{name} {a} वरून वाढून {b} झाले.", no_rise="तुमच्या कोणत्याही subscription ची किंमत वाढलेली नाही.",
        gone="{name} ने शेवटचे पैसे {day} रोजी घेतले होते, त्यामुळे ते बंद झालेले दिसते.", no_gone="कोणतेही subscription बंद झालेले नाही.",
        fees="बँकेने एकूण {total} charge घेतला: {items}.", no_fees="बँकेने कोणताही charge घेतला नाही.", fee="{day} रोजी {kind} {amount}",
        kinds=("autopay अयशस्वी झाल्याबद्दल", "कमी balance साठी", "debit card साठी", "SMS alerts साठी", "इतर charge"),
        other="मी तुम्हाला subscription, वाढलेली किंमत, बंद झालेले subscription आणि बँक charge याबद्दल सांगू शकते. तुम्हाला काय जाणून घ्यायचे आहे?"),
    "od": dict(
        months="ଜାନୁଆରୀ ଫେବୃଆରୀ ମାର୍ଚ୍ଚ ଅପ୍ରେଲ ମଇ ଜୁନ ଜୁଲାଇ ଅଗଷ୍ଟ ସେପ୍ଟେମ୍ବର ଅକ୍ଟୋବର ନଭେମ୍ବର ଡିସେମ୍ବର", day="{d} {m}", and_=" ଏବଂ ", more="ଆଉ {n}ଟି",
        subs="ଆପଣ {n}ଟି subscription ପାଇଁ ମାସକୁ {total} ଦିଅନ୍ତି: {items}।", no_subs="କୌଣସି ଚାଲୁ subscription ମିଳିଲା ନାହିଁ।",
        rise="{name} {a} ରୁ ବଢ଼ି {b} ହୋଇଛି।", no_rise="ଆପଣଙ୍କ କୌଣସି subscription ର ଦାମ ବଢ଼ିନାହିଁ।",
        gone="{name} ଶେଷ ଥର {day} ରେ ଟଙ୍କା ନେଇଥିଲା, ତେଣୁ ଏହା ବନ୍ଦ ହୋଇଥିବା ପରି ଲାଗୁଛି।", no_gone="କୌଣସି subscription ବନ୍ଦ ହୋଇନାହିଁ।",
        fees="ବ୍ୟାଙ୍କ ମୋଟ {total} charge ନେଇଛି: {items}।", no_fees="ବ୍ୟାଙ୍କ କୌଣସି charge ନେଇନାହିଁ।", fee="{day} ରେ {kind} {amount}",
        kinds=("autopay ବିଫଳ ପାଇଁ", "କମ୍ balance ପାଇଁ", "debit card ପାଇଁ", "SMS alerts ପାଇଁ", "ଅନ୍ୟ charge"),
        other="ମୁଁ ଆପଣଙ୍କ subscription, ବଢ଼ିଥିବା ଦାମ, ବନ୍ଦ subscription ଏବଂ ବ୍ୟାଙ୍କ charge ବିଷୟରେ କହିପାରିବି। ଆପଣ କଣ ଜାଣିବାକୁ ଚାହାଁନ୍ତି?"),
    "pa": dict(
        months="ਜਨਵਰੀ ਫ਼ਰਵਰੀ ਮਾਰਚ ਅਪ੍ਰੈਲ ਮਈ ਜੂਨ ਜੁਲਾਈ ਅਗਸਤ ਸਤੰਬਰ ਅਕਤੂਬਰ ਨਵੰਬਰ ਦਸੰਬਰ", day="{d} {m}", and_=" ਅਤੇ ", more="{n} ਹੋਰ",
        subs="ਤੁਸੀਂ {n} subscription ਲਈ ਹਰ ਮਹੀਨੇ {total} ਦਿੰਦੇ ਹੋ: {items}।", no_subs="ਕੋਈ ਚਾਲੂ subscription ਨਹੀਂ ਮਿਲਿਆ।",
        rise="{name} {a} ਤੋਂ ਵਧ ਕੇ {b} ਹੋ ਗਿਆ।", no_rise="ਤੁਹਾਡੇ ਕਿਸੇ subscription ਦੀ ਕੀਮਤ ਨਹੀਂ ਵਧੀ।",
        gone="{name} ਨੇ ਆਖਰੀ ਵਾਰ {day} ਨੂੰ ਪੈਸੇ ਲਏ ਸਨ, ਇਸ ਲਈ ਇਹ ਬੰਦ ਲੱਗਦਾ ਹੈ।", no_gone="ਕੋਈ subscription ਬੰਦ ਨਹੀਂ ਹੋਇਆ।",
        fees="ਬੈਂਕ ਨੇ ਕੁੱਲ {total} charge ਲਿਆ: {items}।", no_fees="ਬੈਂਕ ਨੇ ਕੋਈ charge ਨਹੀਂ ਲਿਆ।", fee="{day} ਨੂੰ {kind} {amount}",
        kinds=("autopay ਫੇਲ੍ਹ ਹੋਣ ਲਈ", "ਘੱਟ balance ਲਈ", "debit card ਲਈ", "SMS alerts ਲਈ", "ਹੋਰ charge"),
        other="ਮੈਂ ਤੁਹਾਡੇ subscription, ਵਧੀ ਹੋਈ ਕੀਮਤ, ਬੰਦ subscription ਅਤੇ ਬੈਂਕ charge ਬਾਰੇ ਦੱਸ ਸਕਦੀ ਹਾਂ। ਤੁਸੀਂ ਕੀ ਜਾਣਨਾ ਚਾਹੁੰਦੇ ਹੋ?"),
    "ta": dict(
        months="ஜனவரி பிப்ரவரி மார்ச் ஏப்ரல் மே ஜூன் ஜூலை ஆகஸ்ட் செப்டம்பர் அக்டோபர் நவம்பர் டிசம்பர்", day="{m} {d}", and_=" மற்றும் ", more="மேலும் {n}",
        subs="நீங்கள் {n} subscription-களுக்கு மாதம் {total} செலுத்துகிறீர்கள்: {items}.", no_subs="செயலில் உள்ள subscription எதுவும் இல்லை.",
        rise="{name} {a} இலிருந்து {b} ஆக உயர்ந்துள்ளது.", no_rise="உங்கள் எந்த subscription-இன் விலையும் அதிகரிக்கவில்லை.",
        gone="{name} கடைசியாக {day} அன்று பணம் எடுத்தது, அதனால் அது நிறுத்தப்பட்டதாகத் தெரிகிறது.", no_gone="எந்த subscription-உம் நிறுத்தப்படவில்லை.",
        fees="வங்கி மொத்தம் {total} கட்டணம் எடுத்தது: {items}.", no_fees="வங்கி எந்தக் கட்டணமும் எடுக்கவில்லை.", fee="{day} அன்று {kind} {amount}",
        kinds=("autopay தோல்விக்கு", "குறைந்த balance-க்கு", "debit card-க்கு", "SMS alerts-க்கு", "வேறு கட்டணம்"),
        other="உங்கள் subscription, விலை உயர்வு, நிறுத்தப்பட்ட subscription மற்றும் வங்கிக் கட்டணம் பற்றி என்னால் சொல்ல முடியும். எதைத் தெரிந்துகொள்ள விரும்புகிறீர்கள்?"),
    "te": dict(
        months="జనవరి ఫిబ్రవరి మార్చి ఏప్రిల్ మే జూన్ జూలై ఆగస్టు సెప్టెంబర్ అక్టోబర్ నవంబర్ డిసెంబర్", day="{m} {d}", and_=" మరియు ", more="మరో {n}",
        subs="మీరు {n} subscription కోసం నెలకు {total} చెల్లిస్తున్నారు: {items}.", no_subs="ప్రస్తుతం నడుస్తున్న subscription ఏదీ లేదు.",
        rise="{name} {a} నుండి {b} కి పెరిగింది.", no_rise="మీ subscription ఏదీ ధర పెరగలేదు.",
        gone="{name} చివరిసారి {day} న డబ్బు తీసుకుంది, కాబట్టి అది ఆగిపోయినట్లు ఉంది.", no_gone="ఏ subscription ఆగిపోలేదు.",
        fees="బ్యాంకు మొత్తం {total} charge తీసుకుంది: {items}.", no_fees="బ్యాంకు ఎలాంటి charge తీసుకోలేదు.", fee="{day} న {kind} {amount}",
        kinds=("autopay విఫలమైనందుకు", "తక్కువ balance కు", "debit card కు", "SMS alerts కు", "ఇతర charge"),
        other="మీ subscription, పెరిగిన ధర, ఆగిపోయిన subscription మరియు బ్యాంకు charge గురించి నేను చెప్పగలను. మీరు ఏమి తెలుసుకోవాలనుకుంటున్నారు?"),
}
