"""Vetted, general pregnancy-information knowledge base (English / Hindi / Marathi).

The assistant ONLY answers from these entries (retrieval, not free generation), so it can
never invent medical advice. Have a qualified clinician review the wording before any
real-world use.
"""
from __future__ import annotations

TOPICS: dict[str, dict] = {
    "greeting": {
        "weight": 1,
        "keywords": ["hello", "hi", "hey", "namaste", "नमस्ते", "नमस्कार", "हेलो", "हॅलो"],
        "title": {"en": "Hello", "hi": "नमस्ते", "mr": "नमस्कार"},
        "question": {"en": "", "hi": "", "mr": ""},
        "answer": {
            "en": "Hello! I am JANANI's pregnancy assistant. Ask me about food, check-ups, vaccines, tablets, government schemes and more. I share general information only — your ASHA, nurse or doctor knows your case best.",
            "hi": "नमस्ते! मैं JANANI की गर्भावस्था सहायक हूं। आप मुझसे खान-पान, जांच, टीके, गोलियां, सरकारी योजनाओं आदि के बारे में पूछ सकती हैं। मैं सिर्फ सामान्य जानकारी देती हूं — आपकी आशा, नर्स या डॉक्टर आपके मामले को सबसे बेहतर जानते हैं।",
            "mr": "नमस्कार! मी JANANI ची गर्भावस्था सहायक आहे. आहार, तपासण्या, लसी, गोळ्या, सरकारी योजना इत्यादींबद्दल मला विचारा. मी फक्त सर्वसाधारण माहिती देते — तुमची आशा, नर्स किंवा डॉक्टर तुमचे प्रकरण सर्वोत्तम जाणतात.",
        },
    },
    "danger_signs": {
        "weight": 3,
        "keywords": ["danger sign", "warning sign", "when to go to hospital", "when to see a doctor", "खतरे", "खतरनाक लक्षण", "खतरे के लक्षण", "कब अस्पताल", "धोक्याची", "धोक्याची लक्षणे", "कधी रुग्णालय"],
        "title": {"en": "Danger signs", "hi": "खतरे के लक्षण", "mr": "धोक्याची लक्षणे"},
        "question": {"en": "What are the danger signs in pregnancy?", "hi": "गर्भावस्था में खतरे के लक्षण क्या हैं?", "mr": "गर्भावस्थेतील धोक्याची लक्षणे कोणती?"},
        "answer": {
            "en": "Go to a hospital immediately or call 108 if you have:\n• Heavy bleeding\n• Fits (convulsions) or fainting\n• Severe headache with blurred vision\n• Reduced or no baby movement\n• Water leaking or labour pains before 9 months\n• High fever or severe abdominal pain\n• Difficulty in breathing\n• Constant vomiting, or swelling of face and hands",
            "hi": "इनमें से कोई भी लक्षण हो तो तुरंत अस्पताल जाएं या 108 पर कॉल करें:\n• बहुत ज़्यादा रक्तस्राव\n• दौरे पड़ना या बेहोशी\n• तेज़ सिरदर्द के साथ धुंधला दिखना\n• बच्चे की हलचल कम या बंद होना\n• 9 महीने से पहले पानी रिसना या प्रसव पीड़ा\n• तेज़ बुखार या पेट में तेज़ दर्द\n• सांस लेने में तकलीफ\n• लगातार उल्टी, या चेहरे और हाथों में सूजन",
            "mr": "यापैकी कोणतेही लक्षण असल्यास लगेच रुग्णालयात जा किंवा १०८ वर कॉल करा:\n• खूप रक्तस्राव\n• झटके येणे किंवा बेशुद्ध होणे\n• तीव्र डोकेदुखीसह अंधुक दिसणे\n• बाळाची हालचाल कमी होणे किंवा थांबणे\n• ९ महिन्यांपूर्वी पाणी गळणे किंवा प्रसववेदना\n• तीव्र ताप किंवा पोटात तीव्र दुखणे\n• श्वास घेण्यास त्रास\n• सतत उलट्या, किंवा चेहरा व हातांवर सूज",
        },
    },
    "nutrition": {
        "weight": 2,
        "keywords": ["diet", "food", "eat", "nutrition", "meal", "protein", "hungry", "खाना", "खाएं", "आहार", "भोजन", "पोषण", "खान-पान", "जेवण", "खाणे", "खावे", "पोषक"],
        "title": {"en": "Healthy eating", "hi": "पौष्टिक आहार", "mr": "पौष्टिक आहार"},
        "question": {"en": "What should I eat during pregnancy?", "hi": "गर्भावस्था में मुझे क्या खाना चाहिए?", "mr": "गर्भावस्थेत मी काय खावे?"},
        "answer": {
            "en": "Eat a balanced diet in small, frequent meals:\n• Dal, pulses, eggs, milk or curd for protein and calcium\n• Green leafy vegetables, seasonal fruits and nuts\n• Whole grains like roti, jowar, bajra or brown rice\n• Drink plenty of clean water\nIn the 2nd and 3rd trimester you need a little extra food each day. Do not skip meals or follow crash diets.",
            "hi": "छोटे-छोटे अंतराल पर संतुलित भोजन करें:\n• प्रोटीन और कैल्शियम के लिए दाल, अंडा, दूध या दही\n• हरी पत्तेदार सब्जियां, मौसमी फल और मेवे\n• रोटी, ज्वार, बाजरा या ब्राउन राइस जैसे साबुत अनाज\n• खूब साफ पानी पिएं\nदूसरी और तीसरी तिमाही में रोज़ थोड़ा अतिरिक्त भोजन चाहिए। खाना न छोड़ें और कोई क्रैश डाइट न करें।",
            "mr": "थोड्या थोड्या अंतराने संतुलित आहार घ्या:\n• प्रथिने व कॅल्शियमसाठी डाळी, अंडी, दूध किंवा दही\n• हिरव्या पालेभाज्या, हंगामी फळे आणि सुकामेवा\n• पोळी, ज्वारी, बाजरी किंवा ब्राऊन राइस यांसारखी संपूर्ण धान्ये\n• भरपूर स्वच्छ पाणी प्या\nदुसऱ्या व तिसऱ्या तिमाहीत रोज थोडे जास्त अन्न लागते. जेवण टाळू नका आणि कडक डाएट करू नका.",
        },
    },
    "iron_calcium": {
        "weight": 3,
        "keywords": ["iron", "folic", "ifa", "calcium", "tablet", "tablets", "pills", "आयरन", "आयर्न", "फोलिक", "कैल्शियम", "गोली", "गोलियां", "लोह", "फॉलिक", "कॅल्शियम", "गोळी", "गोळ्या"],
        "title": {"en": "Iron, folic acid & calcium", "hi": "आयरन, फोलिक एसिड और कैल्शियम", "mr": "आयर्न, फॉलिक ॲसिड व कॅल्शियम"},
        "question": {"en": "How do I take iron and calcium tablets?", "hi": "आयरन और कैल्शियम की गोलियां कैसे लें?", "mr": "आयर्न व कॅल्शियमच्या गोळ्या कशा घ्याव्यात?"},
        "answer": {
            "en": "• Take 1 iron-folic acid (IFA) tablet daily, given free by your ASHA/ANM — usually from the 4th month (after about 14 weeks); folic acid is advised even earlier\n• Take it with something sour like lemon or amla; avoid tea/coffee near the dose\n• Take calcium tablets at a different time from iron\n• Dark stools and mild constipation can happen\n• Never stop or change tablets without advice",
            "hi": "• आपकी आशा/ए.एन.एम. द्वारा मुफ्त दी जाने वाली आयरन-फोलिक एसिड (IFA) की 1 गोली रोज़ लें — आमतौर पर चौथे महीने (लगभग 14 सप्ताह) के बाद से; फोलिक एसिड इससे पहले भी सलाह दी जाती है\n• इसे नींबू या आंवला जैसी खट्टी चीज़ के साथ लें; गोली के समय चाय/कॉफी से बचें\n• कैल्शियम की गोली आयरन से अलग समय पर लें\n• मल का रंग गहरा होना और हल्की कब्ज़ हो सकती है\n• सलाह के बिना गोलियां बंद या बदलें नहीं",
            "mr": "• तुमच्या आशा/ए.एन.एम. कडून मोफत मिळणारी आयर्न-फॉलिक ॲसिड (IFA) ची १ गोळी रोज घ्या — साधारणतः चौथ्या महिन्यापासून (सुमारे १४ आठवड्यांनंतर); फॉलिक ॲसिड त्यापूर्वीही सांगितले जाते\n• ती लिंबू किंवा आवळा यांसारख्या आंबट पदार्थासोबत घ्या; गोळी घेताना चहा/कॉफी टाळा\n• कॅल्शियमची गोळी आयर्नपेक्षा वेगळ्या वेळी घ्या\n• शौचाचा रंग गडद होणे व सौम्य बद्धकोष्ठता होऊ शकते\n• सल्ल्याशिवाय गोळ्या बंद किंवा बदलू नका",
        },
    },
    "nausea": {
        "weight": 2,
        "keywords": ["nausea", "morning sickness", "vomit", "vomiting", "nauseous", "मतली", "उल्टी", "उलटी", "जी मिचलाना", "मळमळ", "उलट्या"],
        "title": {"en": "Nausea & morning sickness", "hi": "मतली और उल्टी", "mr": "मळमळ व उलट्या"},
        "question": {"en": "What can I do about nausea and vomiting?", "hi": "मतली और उल्टी में क्या करें?", "mr": "मळमळ व उलट्यांवर काय करावे?"},
        "answer": {
            "en": "Nausea and vomiting are common in the first trimester.\n• Eat a small dry snack (biscuit, poha) before getting out of bed\n• Sip water, lemon water or ginger tea\n• Avoid very spicy or oily food\n• Rest and get fresh air\nTell your ASHA or nurse if you cannot keep any food or water down — that needs medical care.",
            "hi": "पहली तिमाही में मतली और उल्टी आम है।\n• बिस्तर से उठने से पहले हल्का सूखा नाश्ता (बिस्कुट, पोहा) लें\n• पानी, नींबू पानी या अदरक की चाय घूंट-घूंट पिएं\n• बहुत तीखा या तैलीय खाना न खाएं\n• आराम करें और खुली हवा लें\nअगर आप कुछ भी खा-पी नहीं पा रही हैं तो तुरंत आशा या नर्स को बताएं — इसमें इलाज की ज़रूरत होती है।",
            "mr": "पहिल्या तिमाहीत मळमळ व उलट्या होणे सामान्य आहे.\n• अंथरुणातून उठण्यापूर्वी थोडा कोरडा नाश्ता (बिस्किट, पोहे) घ्या\n• पाणी, लिंबू पाणी किंवा आल्याचा चहा थोडा थोडा प्या\n• खूप तिखट किंवा तेलकट अन्न टाळा\n• विश्रांती घ्या व मोकळी हवा घ्या\nकाहीही खाणे-पिणे राहत नसेल तर लगेच आशा किंवा नर्सला सांगा — यासाठी उपचारांची गरज असते.",
        },
    },
    "checkups": {
        "weight": 2,
        "keywords": ["check-up", "checkup", "check up", "anc", "scan", "ultrasound", "sonography", "pmsma", "visit", "जांच", "जाँच", "चेकअप", "अल्ट्रासाउंड", "सोनोग्राफी", "तपासणी", "अल्ट्रासाऊंड"],
        "title": {"en": "Check-ups & scans", "hi": "जांच और स्कैन", "mr": "तपासण्या व सोनोग्राफी"},
        "question": {"en": "How many check-ups do I need?", "hi": "मुझे कितनी जांच करानी चाहिए?", "mr": "मला किती तपासण्या कराव्या लागतील?"},
        "answer": {
            "en": "Have at least 4 antenatal check-ups: in the first 12 weeks, between 14–26 weeks, 28–34 weeks, and from 36 weeks.\n• On the 9th of every month free check-ups by doctors are offered at government facilities (PMSMA)\n• Checks include weight, blood pressure, haemoglobin, urine and ultrasound as advised\n• Always carry your Mother and Child Protection (MCP) card\nOpen the Pregnancy Timeline in JANANI to see your personal dates.",
            "hi": "कम से कम 4 प्रसवपूर्व जांच कराएं: पहले 12 सप्ताह में, 14–26 सप्ताह के बीच, 28–34 सप्ताह के बीच और 36 सप्ताह के बाद।\n• हर महीने की 9 तारीख को सरकारी स्वास्थ्य केंद्रों पर डॉक्टरों द्वारा मुफ्त जांच होती है (PMSMA)\n• जांच में वज़न, रक्तचाप, हीमोग्लोबिन, पेशाब और सलाह के अनुसार अल्ट्रासाउंड शामिल हैं\n• अपना मातृ एवं शिशु सुरक्षा (MCP) कार्ड हमेशा साथ रखें\nअपनी व्यक्तिगत तारीखें देखने के लिए JANANI में गर्भावस्था टाइमलाइन खोलें।",
            "mr": "किमान ४ प्रसूतिपूर्व तपासण्या करा: पहिल्या १२ आठवड्यांत, १४–२६ आठवड्यांदरम्यान, २८–३४ आठवड्यांदरम्यान आणि ३६ आठवड्यांनंतर.\n• दर महिन्याच्या ९ तारखेला सरकारी आरोग्य केंद्रांवर डॉक्टरांकडून मोफत तपासणी केली जाते (PMSMA)\n• तपासणीत वजन, रक्तदाब, हिमोग्लोबिन, लघवी आणि सल्ल्यानुसार सोनोग्राफी यांचा समावेश असतो\n• तुमचे माता व बाल संरक्षण (MCP) कार्ड नेहमी सोबत ठेवा\nतुमच्या वैयक्तिक तारखा पाहण्यासाठी JANANI मधील गर्भधारणा टाइमलाइन उघडा.",
        },
    },
    "vaccines": {
        "weight": 3,
        "keywords": ["vaccine", "vaccination", "tetanus", "injection", "immunization", "immunisation", " td ", "टीका", "टीके", "टिटनेस", "इंजेक्शन", "टीकाकरण", "लस", "लसी", "धनुर्वात", "लसीकरण"],
        "title": {"en": "Vaccines (Td)", "hi": "टीके (Td)", "mr": "लसी (Td)"},
        "question": {"en": "Which vaccine do I need?", "hi": "मुझे कौन-सा टीका लगवाना चाहिए?", "mr": "मला कोणती लस घ्यावी लागेल?"},
        "answer": {
            "en": "The tetanus-diphtheria (Td) vaccine protects mother and baby. Usually 2 doses are given during pregnancy (or 1 booster if you were vaccinated recently). It is free at government facilities through your ANM/ASHA. Ask them to record it on your MCP card. Do not take any other vaccine or injection without medical advice.",
            "hi": "टिटनेस-डिप्थीरिया (Td) का टीका मां और बच्चे दोनों को बचाता है। आमतौर पर गर्भावस्था में 2 खुराकें दी जाती हैं (या हाल में टीका लगा हो तो 1 बूस्टर)। यह आपकी ए.एन.एम./आशा के माध्यम से सरकारी केंद्रों पर मुफ्त है। इसे अपने MCP कार्ड में दर्ज करवाएं। चिकित्सकीय सलाह के बिना कोई और टीका या इंजेक्शन न लें।",
            "mr": "धनुर्वात-घटसर्प (Td) लस आई व बाळ दोघांचे संरक्षण करते. साधारणपणे गर्भावस्थेत २ मात्रा दिल्या जातात (किंवा अलीकडे लस घेतली असल्यास १ बूस्टर). ही लस तुमच्या ए.एन.एम./आशा मार्फत सरकारी केंद्रांवर मोफत मिळते. तिची नोंद MCP कार्डवर करून घ्या. वैद्यकीय सल्ल्याशिवाय इतर कोणतीही लस किंवा इंजेक्शन घेऊ नका.",
        },
    },
    "movement": {
        "weight": 2,
        "keywords": ["movement", "kick", "kicks", "kicking", "हलचल", "हरकत", "लात", "हालचाल", "लाथ"],
        "title": {"en": "Baby movements", "hi": "बच्चे की हलचल", "mr": "बाळाची हालचाल"},
        "question": {"en": "When will I feel my baby move?", "hi": "बच्चे की हलचल कब महसूस होगी?", "mr": "बाळाची हालचाल कधी जाणवेल?"},
        "answer": {
            "en": "You usually start to feel your baby move between 18 and 22 weeks (sometimes earlier in a second pregnancy). Notice your baby's usual pattern each day. If movements become less than usual or stop, do not wait — go to the nearest health facility or call 108 right away.",
            "hi": "आमतौर पर 18 से 22 सप्ताह के बीच बच्चे की हलचल महसूस होने लगती है (दूसरी गर्भावस्था में कभी-कभी पहले)। रोज़ बच्चे की सामान्य हलचल पर ध्यान दें। अगर हलचल सामान्य से कम हो जाए या बंद हो जाए तो इंतज़ार न करें — तुरंत नज़दीकी स्वास्थ्य केंद्र जाएं या 108 पर कॉल करें।",
            "mr": "साधारणतः १८ ते २२ आठवड्यांदरम्यान बाळाची हालचाल जाणवू लागते (दुसऱ्या गर्भधारणेत कधी कधी आधी). दररोज बाळाच्या नेहमीच्या हालचालींकडे लक्ष द्या. हालचाल नेहमीपेक्षा कमी झाली किंवा थांबली तर थांबू नका — लगेच जवळच्या आरोग्य केंद्रात जा किंवा १०८ वर कॉल करा.",
        },
    },
    "exercise_rest": {
        "weight": 2,
        "keywords": ["exercise", "walk", "walking", "yoga", "rest", "sleep", "sleeping", "work", "व्यायाम", "सैर", "चलना", "आराम", "नींद", "सोना", "काम", "झोप", "विश्रांती", "चालणे"],
        "title": {"en": "Exercise, rest & sleep", "hi": "व्यायाम, आराम और नींद", "mr": "व्यायाम, विश्रांती व झोप"},
        "question": {"en": "Can I exercise or work during pregnancy?", "hi": "क्या मैं गर्भावस्था में व्यायाम या काम कर सकती हूं?", "mr": "गर्भावस्थेत मी व्यायाम किंवा काम करू शकते का?"},
        "answer": {
            "en": "• Gentle daily walking and normal household work are usually fine\n• Rest during the day and sleep 8 hours at night; in the later months sleep on your left side\n• Avoid lifting heavy loads and standing for very long\n• Stop and seek advice if you have pain, bleeding or breathlessness\nIf your doctor has advised bed rest, follow that.",
            "hi": "• रोज़ हल्की सैर और सामान्य घरेलू काम आमतौर पर ठीक हैं\n• दिन में आराम करें और रात में 8 घंटे सोएं; बाद के महीनों में बाईं करवट सोएं\n• भारी वज़न उठाने और बहुत देर तक खड़े रहने से बचें\n• दर्द, रक्तस्राव या सांस फूलने पर रुकें और सलाह लें\nअगर डॉक्टर ने पूरा आराम बताया है तो वही मानें।",
            "mr": "• रोज हलका फेरफटका आणि नेहमीची घरगुती कामे साधारणतः चालतात\n• दिवसा विश्रांती घ्या आणि रात्री ८ तास झोपा; शेवटच्या महिन्यांत डाव्या कुशीवर झोपा\n• जड वजन उचलणे व खूप वेळ उभे राहणे टाळा\n• वेदना, रक्तस्राव किंवा दम लागल्यास थांबा व सल्ला घ्या\nडॉक्टरांनी पूर्ण विश्रांती सांगितली असल्यास तसेच करा.",
        },
    },
    "avoid": {
        "weight": 2,
        "keywords": ["smoke", "smoking", "tobacco", "alcohol", "avoid", "medicine", "painkiller", "herbal", "शराब", "तंबाकू", "धूम्रपान", "दवा", "परहेज", "दारू", "तंबाखू", "औषध", "टाळावे"],
        "title": {"en": "What to avoid", "hi": "किससे बचें", "mr": "काय टाळावे"},
        "question": {"en": "What should I avoid during pregnancy?", "hi": "गर्भावस्था में किससे बचना चाहिए?", "mr": "गर्भावस्थेत काय टाळावे?"},
        "answer": {
            "en": "• Do not smoke, chew tobacco or drink alcohol — also avoid smoky rooms\n• Do not take any medicine, herbal or home remedy without asking your doctor/ANM\n• Use a cleaner cooking fuel or keep the kitchen ventilated\n• Avoid stale or uncovered food\nIf you need help quitting tobacco, speak to your ASHA.",
            "hi": "• धूम्रपान, तंबाकू चबाना या शराब बिल्कुल न करें — धुएं वाले कमरों से भी बचें\n• डॉक्टर/ए.एन.एम. से पूछे बिना कोई दवा, जड़ी-बूटी या घरेलू नुस्खा न लें\n• खाना बनाने के लिए साफ ईंधन इस्तेमाल करें या रसोई में हवा का रास्ता रखें\n• बासी या खुला खाना न खाएं\nतंबाकू छोड़ने में मदद चाहिए तो अपनी आशा से बात करें।",
            "mr": "• धूम्रपान, तंबाखू खाणे किंवा दारू पिणे पूर्णपणे टाळा — धुराच्या खोलीतही थांबू नका\n• डॉक्टर/ए.एन.एम. ला विचारल्याशिवाय कोणतेही औषध, वनौषधी किंवा घरगुती उपाय घेऊ नका\n• स्वयंपाकासाठी स्वच्छ इंधन वापरा किंवा स्वयंपाकघरात हवा खेळती ठेवा\n• शिळे किंवा उघडे अन्न खाऊ नका\nतंबाखू सोडण्यासाठी मदत हवी असल्यास तुमच्या आशाशी बोला.",
        },
    },
    "delivery_prep": {
        "weight": 2,
        "keywords": ["delivery", "birth plan", "hospital bag", "labour", "labor", "jsy", "prepare", "डिलीवरी", "प्रसव", "अस्पताल", "तैयारी", "प्रसूती", "रुग्णालय", "तयारी", "बॅग"],
        "title": {"en": "Preparing for delivery", "hi": "प्रसव की तैयारी", "mr": "प्रसूतीची तयारी"},
        "question": {"en": "How should I prepare for delivery?", "hi": "प्रसव की तैयारी कैसे करूं?", "mr": "प्रसूतीची तयारी कशी करावी?"},
        "answer": {
            "en": "Plan your delivery early:\n• Choose a government or accredited facility and note the hospital phone number\n• Keep your MCP card, ID and bank details ready\n• Arrange transport in advance — ambulance numbers are 108 and 102\n• Pack a bag for you and the baby and decide who will accompany you\n• Delivery at a government facility is free under JSSK\nGo to the facility at once if you notice labour pains, water leaking or any danger sign.",
            "hi": "प्रसव की तैयारी पहले से करें:\n• सरकारी या मान्यता प्राप्त अस्पताल चुनें और उसका फोन नंबर लिख लें\n• MCP कार्ड, पहचान पत्र और बैंक विवरण तैयार रखें\n• पहले से वाहन की व्यवस्था रखें — एम्बुलेंस नंबर 108 और 102 हैं\n• अपने और बच्चे के लिए बैग तैयार रखें और तय करें कि साथ कौन जाएगा\n• सरकारी अस्पताल में प्रसव JSSK के तहत मुफ्त है\nप्रसव पीड़ा, पानी रिसने या कोई खतरे का लक्षण दिखे तो तुरंत अस्पताल जाएं।",
            "mr": "प्रसूतीची तयारी आधीपासून करा:\n• सरकारी किंवा मान्यताप्राप्त रुग्णालय निवडा व त्याचा फोन नंबर लिहून ठेवा\n• MCP कार्ड, ओळखपत्र व बँक तपशील तयार ठेवा\n• वाहनाची आधीच व्यवस्था करा — रुग्णवाहिका क्रमांक १०८ आणि १०२ आहेत\n• स्वतःसाठी व बाळासाठी बॅग भरून ठेवा आणि सोबत कोण येणार ते ठरवा\n• सरकारी रुग्णालयात प्रसूती JSSK अंतर्गत मोफत आहे\nप्रसववेदना, पाणी गळणे किंवा कोणतेही धोक्याचे लक्षण दिसल्यास लगेच रुग्णालयात जा.",
        },
    },
    "breastfeeding": {
        "weight": 3,
        "keywords": ["breastfeed", "breastfeeding", "breast milk", "newborn", "colostrum", "स्तनपान", "दूध पिलाना", "नवजात", "खीस", "दूध पाजणे", "चीक", "नवजात बाळ"],
        "title": {"en": "Breastfeeding", "hi": "स्तनपान", "mr": "स्तनपान"},
        "question": {"en": "Tell me about breastfeeding", "hi": "स्तनपान के बारे में बताइए", "mr": "स्तनपानाबद्दल सांगा"},
        "answer": {
            "en": "• Start breastfeeding within one hour of birth; the first yellow milk (colostrum) protects the baby\n• Give only breast milk for the first 6 months — no water, honey or top milk\n• Feed whenever the baby wants, day and night\n• After 6 months add home-cooked foods and continue breastfeeding up to 2 years or more\nYour ASHA can help with positioning and latch.",
            "hi": "• जन्म के एक घंटे के अंदर स्तनपान शुरू करें; पहला पीला दूध (खीस) बच्चे की रक्षा करता है\n• पहले 6 महीने सिर्फ मां का दूध दें — पानी, शहद या ऊपर का दूध नहीं\n• दिन-रात बच्चा जब मांगे तब दूध पिलाएं\n• 6 महीने के बाद घर का पूरक आहार शुरू करें और 2 साल या उससे अधिक तक स्तनपान जारी रखें\nसही तरीके से दूध पिलाने में आपकी आशा मदद कर सकती हैं।",
            "mr": "• जन्मानंतर एका तासाच्या आत स्तनपान सुरू करा; पहिले पिवळे दूध (चीक) बाळाचे रक्षण करते\n• पहिले ६ महिने फक्त आईचे दूध द्या — पाणी, मध किंवा वरचे दूध नको\n• दिवस-रात्र बाळ मागेल तेव्हा दूध पाजा\n• ६ महिन्यांनंतर घरचे पूरक अन्न सुरू करा आणि २ वर्षे किंवा अधिक काळ स्तनपान सुरू ठेवा\nयोग्य पद्धतीने दूध पाजण्यासाठी तुमची आशा मदत करू शकते.",
        },
    },
    "hygiene": {
        "weight": 2,
        "keywords": ["hygiene", "clean", "wash", "mosquito", "drinking water", "safe water", "स्वच्छता", "साफ", "सफाई", "हाथ धोना", "मच्छर", "स्वच्छ", "हात धुणे", "मच्छर"],
        "title": {"en": "Hygiene & safe water", "hi": "स्वच्छता और साफ पानी", "mr": "स्वच्छता व शुद्ध पाणी"},
        "question": {"en": "How do I stay clean and safe from infections?", "hi": "संक्रमण से कैसे बचें?", "mr": "संसर्गापासून कसे वाचावे?"},
        "answer": {
            "en": "• Drink boiled or filtered water and wash fruits and vegetables\n• Wash hands with soap before eating and cooking and after using the toilet\n• Sleep under a mosquito net, especially in malaria areas\n• Keep your surroundings clean and use a toilet\nTell your ASHA about fever, loose motions or skin rashes.",
            "hi": "• उबला या छना हुआ पानी पिएं और फल-सब्जियां धोकर खाएं\n• खाने और पकाने से पहले तथा शौच के बाद साबुन से हाथ धोएं\n• मच्छरदानी में सोएं, खासकर मलेरिया वाले इलाकों में\n• आसपास सफाई रखें और शौचालय का उपयोग करें\nबुखार, दस्त या त्वचा पर चकत्ते हों तो आशा को बताएं।",
            "mr": "• उकळलेले किंवा गाळलेले पाणी प्या आणि फळे-भाज्या धुऊन खा\n• जेवण व स्वयंपाकापूर्वी तसेच शौचानंतर साबणाने हात धुवा\n• मच्छरदाणीत झोपा, विशेषतः हिवतापाच्या भागात\n• परिसर स्वच्छ ठेवा आणि शौचालयाचा वापर करा\nताप, जुलाब किंवा त्वचेवर पुरळ असल्यास आशाला सांगा.",
        },
    },
    "mental_health": {
        "weight": 2,
        "keywords": ["stress", "anxious", "anxiety", "worried", "worry", "sad", "mood", "depressed", "fear", "scared", "तनाव", "चिंता", "उदास", "डर", "घबराहट", "ताण", "काळजी", "भीती", "उदासी", "घाबरते"],
        "title": {"en": "Feelings & mental health", "hi": "भावनाएं और मानसिक स्वास्थ्य", "mr": "भावना व मानसिक आरोग्य"},
        "question": {"en": "I feel worried and stressed", "hi": "मुझे चिंता और तनाव हो रहा है", "mr": "मला काळजी व ताण वाटतो"},
        "answer": {
            "en": "Mood changes, worry and tiredness are common in pregnancy.\n• Talk to your family, ASHA or nurse about how you feel\n• Rest, eat well and take short walks\n• Keep a calm routine and sleep enough\nIf you feel very sad for many days, hopeless or have thoughts of harming yourself, call Tele-MANAS on 14416 or 112 right now and tell someone close to you.",
            "hi": "गर्भावस्था में मूड बदलना, चिंता और थकान आम है।\n• अपने परिवार, आशा या नर्स से अपनी भावनाओं के बारे में बात करें\n• आराम करें, अच्छा खाएं और थोड़ी सैर करें\n• शांत दिनचर्या और पर्याप्त नींद रखें\nअगर आप कई दिनों से बहुत उदास हैं, निराश महसूस करती हैं या खुद को नुकसान पहुंचाने के विचार आते हैं तो अभी टेली-मानस 14416 या 112 पर कॉल करें और किसी अपने को बताएं।",
            "mr": "गर्भावस्थेत मनःस्थिती बदलणे, काळजी वाटणे व थकवा सामान्य आहे.\n• तुमच्या कुटुंबाशी, आशा किंवा नर्सशी तुमच्या भावनांबद्दल बोला\n• विश्रांती घ्या, चांगले खा आणि थोडे चाला\n• शांत दिनक्रम व पुरेशी झोप ठेवा\nअनेक दिवस खूप उदास वाटत असेल, निराशा वाटत असेल किंवा स्वतःला इजा करण्याचे विचार येत असतील तर आत्ताच टेली-मानस १४४१६ किंवा ११२ वर कॉल करा आणि जवळच्या व्यक्तीला सांगा.",
        },
    },
    "schemes": {
        "weight": 3,
        "keywords": ["scheme", "schemes", "benefit", "benefits", "government", "money", "cash", "jssk", "pmmvy", "योजना", "लाभ", "सरकारी", "पैसे", "नकद", "सहाय्य", "अनुदान"],
        "title": {"en": "Government schemes", "hi": "सरकारी योजनाएं", "mr": "सरकारी योजना"},
        "question": {"en": "Which government schemes can help me?", "hi": "कौन-सी सरकारी योजनाएं मेरी मदद कर सकती हैं?", "mr": "कोणत्या सरकारी योजना मला मदत करू शकतात?"},
        "answer": {
            "en": "Government schemes can support mothers — for example JSY (cash support for hospital delivery), PMMVY (cash support for a first child), JSSK (free delivery, medicines, diet and transport at government hospitals) and PMSMA (free check-up on the 9th of each month). Eligibility depends on your situation. Open the Schemes page in JANANI to check which ones may apply to you.",
            "hi": "सरकारी योजनाएं माताओं की मदद करती हैं — जैसे JSY (अस्पताल में प्रसव पर नकद सहायता), PMMVY (पहले बच्चे पर नकद सहायता), JSSK (सरकारी अस्पताल में मुफ्त प्रसव, दवाएं, भोजन और परिवहन) और PMSMA (हर महीने की 9 तारीख को मुफ्त जांच)। पात्रता आपकी स्थिति पर निर्भर करती है। आपके लिए कौन-सी योजना लागू हो सकती है यह जानने के लिए JANANI में योजनाएं पेज खोलें।",
            "mr": "सरकारी योजना मातांना मदत करतात — उदा. JSY (रुग्णालयात प्रसूतीसाठी रोख सहाय्य), PMMVY (पहिल्या अपत्यासाठी रोख सहाय्य), JSSK (सरकारी रुग्णालयात मोफत प्रसूती, औषधे, आहार व वाहतूक) आणि PMSMA (दर महिन्याच्या ९ तारखेला मोफत तपासणी). पात्रता तुमच्या परिस्थितीवर अवलंबून असते. तुम्हाला कोणत्या योजना लागू होऊ शकतात हे पाहण्यासाठी JANANI मधील योजना पेज उघडा.",
        },
    },
    "bp_sugar": {
        "weight": 3,
        "keywords": ["blood pressure", "bp", "sugar", "diabetes", "hypertension", "haemoglobin", "hemoglobin", "hb", "बीपी", "रक्तचाप", "शुगर", "मधुमेह", "हीमोग्लोबिन", "रक्तदाब", "साखर", "हिमोग्लोबिन"],
        "title": {"en": "BP, sugar & haemoglobin", "hi": "बीपी, शुगर और हीमोग्लोबिन", "mr": "बीपी, साखर व हिमोग्लोबिन"},
        "question": {"en": "Why are BP and sugar checked?", "hi": "बीपी और शुगर की जांच क्यों होती है?", "mr": "बीपी व साखर का तपासतात?"},
        "answer": {
            "en": "Blood pressure, sugar (glucose) and haemoglobin are checked at antenatal visits because high BP, high sugar or anaemia can affect mother and baby.\n• Do not miss your check-ups\n• Reduce very salty food and eat regularly\n• Get urgent help for severe headache, blurred vision, face/hand swelling or fits\nYour nurse or ASHA will tell you if you need extra monitoring.",
            "hi": "प्रसवपूर्व जांच में रक्तचाप, शुगर और हीमोग्लोबिन जांचे जाते हैं क्योंकि उच्च रक्तचाप, शुगर या खून की कमी मां और बच्चे को प्रभावित कर सकती है।\n• जांच न छोड़ें\n• बहुत नमकीन खाना कम करें और समय पर खाएं\n• तेज़ सिरदर्द, धुंधला दिखना, चेहरे/हाथों में सूजन या दौरे पड़ने पर तुरंत मदद लें\nअतिरिक्त निगरानी की ज़रूरत हो तो आपकी नर्स या आशा बताएंगी।",
            "mr": "प्रसूतिपूर्व तपासणीत रक्तदाब, साखर आणि हिमोग्लोबिन तपासले जातात कारण उच्च रक्तदाब, साखर किंवा रक्तक्षय आई व बाळावर परिणाम करू शकतो.\n• तपासण्या चुकवू नका\n• खूप खारट अन्न कमी करा आणि वेळेवर खा\n• तीव्र डोकेदुखी, अंधुक दिसणे, चेहरा/हातांवर सूज किंवा झटके आल्यास त्वरित मदत घ्या\nअतिरिक्त देखरेख हवी असल्यास तुमची नर्स किंवा आशा सांगेल.",
        },
    },
    "travel": {
        "weight": 2,
        "keywords": ["travel", "journey", "trip", "यात्रा", "सफर", "सफ़र", "प्रवास"],
        "title": {"en": "Travelling", "hi": "यात्रा", "mr": "प्रवास"},
        "question": {"en": "Is it safe to travel?", "hi": "क्या यात्रा करना सुरक्षित है?", "mr": "प्रवास करणे सुरक्षित आहे का?"},
        "answer": {
            "en": "Short, necessary trips are usually fine when your pregnancy is going well. Avoid long or rough journeys, especially in the last 2 months. Carry your MCP card, drink water, take breaks, and check with your ASHA/nurse before travelling.",
            "hi": "अगर गर्भावस्था ठीक चल रही है तो छोटी और ज़रूरी यात्राएं आमतौर पर ठीक हैं। लंबी या उबड़-खाबड़ यात्राओं से बचें, खासकर आखिरी 2 महीनों में। MCP कार्ड साथ रखें, पानी पिएं, बीच में रुकें और यात्रा से पहले अपनी आशा/नर्स से पूछ लें।",
            "mr": "गर्भधारणा सुरळीत असेल तर लहान व आवश्यक प्रवास साधारणतः चालतात. लांबचे किंवा खडबडीत प्रवास टाळा, विशेषतः शेवटच्या २ महिन्यांत. MCP कार्ड सोबत ठेवा, पाणी प्या, मध्ये थांबा आणि प्रवासापूर्वी तुमच्या आशा/नर्सला विचारा.",
        },
    },
    "emergency_numbers": {
        "weight": 4,
        "keywords": ["emergency number", "ambulance", "helpline", "108", "112", "102", "14416", "आपातकालीन", "एम्बुलेंस", "हेल्पलाइन", "रुग्णवाहिका", "आणीबाणी", "एम्बुलन्स", "इमरजेंसी"],
        "title": {"en": "Emergency numbers", "hi": "आपातकालीन नंबर", "mr": "आपत्कालीन क्रमांक"},
        "question": {"en": "What are the emergency numbers?", "hi": "आपातकालीन नंबर कौन-से हैं?", "mr": "आपत्कालीन क्रमांक कोणते?"},
        "answer": {
            "en": "Important numbers (India):\n• 112 — any emergency\n• 108 — emergency ambulance\n• 102 — ambulance for pregnant women and infants\n• 14416 — Tele-MANAS mental health helpline\nIn JANANI, tap the red SOS button for one-tap calling and to share your location.",
            "hi": "ज़रूरी नंबर (भारत):\n• 112 — कोई भी आपातकाल\n• 108 — आपातकालीन एम्बुलेंस\n• 102 — गर्भवती महिलाओं और शिशुओं के लिए एम्बुलेंस\n• 14416 — टेली-मानस मानसिक स्वास्थ्य हेल्पलाइन\nJANANI में लाल SOS बटन दबाकर एक टैप में कॉल करें और अपनी लोकेशन साझा करें।",
            "mr": "महत्त्वाचे क्रमांक (भारत):\n• ११२ — कोणतीही आणीबाणी\n• १०८ — आपत्कालीन रुग्णवाहिका\n• १०२ — गर्भवती महिला व बालकांसाठी रुग्णवाहिका\n• १४४१६ — टेली-मानस मानसिक आरोग्य हेल्पलाइन\nJANANI मध्ये लाल SOS बटण दाबून एका टॅपने कॉल करा व तुमचे लोकेशन शेअर करा.",
        },
    },
}

URGENT = {
    "emergency": {
        "en": "⚠️ This sounds serious. Please do not wait — call 108 or 112 now, or go to the nearest hospital immediately. Take someone with you and carry your MCP card. Tap the red SOS button to call and share your location.",
        "hi": "⚠️ यह गंभीर लग रहा है। कृपया इंतज़ार न करें — अभी 108 या 112 पर कॉल करें या तुरंत नज़दीकी अस्पताल जाएं। किसी को साथ ले जाएं और MCP कार्ड रखें। कॉल करने और लोकेशन साझा करने के लिए लाल SOS बटन दबाएं।",
        "mr": "⚠️ हे गंभीर वाटते. कृपया थांबू नका — आत्ताच १०८ किंवा ११२ वर कॉल करा किंवा लगेच जवळच्या रुग्णालयात जा. कोणालातरी सोबत घ्या आणि MCP कार्ड ठेवा. कॉल करण्यासाठी व लोकेशन शेअर करण्यासाठी लाल SOS बटण दाबा.",
    },
    "high": {
        "en": "⚠️ This may need medical attention today. Please contact your ASHA or nurse right away and visit the nearest health facility. If it gets worse, call 108 or 112.",
        "hi": "⚠️ इसमें आज ही चिकित्सा ध्यान की ज़रूरत हो सकती है। कृपया तुरंत अपनी आशा या नर्स से संपर्क करें और नज़दीकी स्वास्थ्य केंद्र जाएं। स्थिति बिगड़े तो 108 या 112 पर कॉल करें।",
        "mr": "⚠️ यासाठी आजच वैद्यकीय लक्ष देण्याची गरज असू शकते. कृपया लगेच तुमची आशा किंवा नर्स यांच्याशी संपर्क साधा आणि जवळच्या आरोग्य केंद्रात जा. स्थिती बिघडल्यास १०८ किंवा ११२ वर कॉल करा.",
    },
    "self_harm": {
        "en": "You are not alone, and help is available right now. Please call Tele-MANAS on 14416 or the emergency number 112, and tell a family member or your ASHA how you feel. Your life matters.",
        "hi": "आप अकेली नहीं हैं, और मदद अभी उपलब्ध है। कृपया टेली-मानस 14416 या आपातकालीन नंबर 112 पर कॉल करें, और अपने परिवार के किसी सदस्य या आशा को बताएं कि आप कैसा महसूस कर रही हैं। आपका जीवन अनमोल है।",
        "mr": "तुम्ही एकट्या नाही आहात, आणि मदत आत्ता उपलब्ध आहे. कृपया टेली-मानस १४४१६ किंवा आपत्कालीन क्रमांक ११२ वर कॉल करा, आणि कुटुंबातील कोणाला किंवा तुमच्या आशाला तुम्हाला कसे वाटते ते सांगा. तुमचे जीवन अमूल्य आहे.",
    },
}

FALLBACK = {
    "en": "I am not sure I understood. I can help with food, tablets, check-ups, vaccines, baby movements, delivery preparation, breastfeeding, government schemes and danger signs. Please try one of the topics below, or ask your ASHA or nurse.",
    "hi": "मैं ठीक से समझ नहीं पाई। मैं खान-पान, गोलियां, जांच, टीके, बच्चे की हलचल, प्रसव की तैयारी, स्तनपान, सरकारी योजनाओं और खतरे के लक्षणों में मदद कर सकती हूं। कृपया नीचे दिए किसी विषय को चुनें, या अपनी आशा या नर्स से पूछें।",
    "mr": "मला नीट समजले नाही. मी आहार, गोळ्या, तपासण्या, लसी, बाळाची हालचाल, प्रसूतीची तयारी, स्तनपान, सरकारी योजना व धोक्याची लक्षणे यात मदत करू शकते. कृपया खालीलपैकी एखादा विषय निवडा, किंवा तुमच्या आशा किंवा नर्सला विचारा.",
}
