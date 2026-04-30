from flask import Blueprint, request, jsonify
import json, re

symptom_bp = Blueprint('symptom', __name__)

# ─── Comprehensive local medical knowledge base ─────────────────────────────
KNOWLEDGE = [
    # (symptom_keywords, condition, speciality, severity_base)
    # EMERGENCY conditions
    (["chest pain","chest tightness","chest pressure","heart attack","crushing chest"],
     "Myocardial Infarction (Heart Attack)", "Cardiology", "Emergency"),
    (["difficulty breathing","cant breathe","shortness of breath","breathless","respiratory distress"],
     "Acute Respiratory Distress", "Cardiology", "Emergency"),
    (["stroke","face drooping","arm weakness","speech difficulty","sudden numbness one side"],
     "Stroke", "Neurology", "Emergency"),
    (["severe head injury","loss of consciousness","unconscious","not responding"],
     "Head Trauma", "Neurology", "Emergency"),
    (["anaphylaxis","severe allergic reaction","throat closing","swelling throat"],
     "Anaphylaxis", "General Physician", "Emergency"),

    # CARDIOLOGY
    (["palpitations","heart racing","irregular heartbeat","fast heartbeat","skipped beat"],
     "Cardiac Arrhythmia", "Cardiology", "High"),
    (["chest pain exertion","angina","chest pain walking"],
     "Angina Pectoris", "Cardiology", "High"),
    (["swollen legs","leg swelling","ankle swelling","breathless lying down"],
     "Congestive Heart Failure", "Cardiology", "High"),
    (["high blood pressure","hypertension","bp high"],
     "Hypertension", "Cardiology", "Moderate"),

    # NEUROLOGY
    (["severe headache","worst headache","thunderclap headache","sudden headache"],
     "Subarachnoid Haemorrhage", "Neurology", "Emergency"),
    (["migraine","one sided headache","throbbing headache","headache with nausea light sensitive"],
     "Migraine", "Neurology", "Moderate"),
    (["seizure","convulsion","fits","epilepsy"],
     "Epilepsy / Seizure Disorder", "Neurology", "High"),
    (["dizziness","vertigo","room spinning","balance problem"],
     "Vestibular Disorder / Vertigo", "Neurology", "Moderate"),
    (["numbness","tingling","pins needles","nerve pain","burning sensation"],
     "Peripheral Neuropathy", "Neurology", "Moderate"),
    (["memory loss","forgetfulness","confusion","dementia"],
     "Cognitive Impairment", "Neurology", "Moderate"),
    (["tremor","shaking","hand trembling","parkinson"],
     "Movement Disorder / Parkinsonism", "Neurology", "Moderate"),

    # GENERAL PHYSICIAN / COMMON
    (["fever","high temperature","chills","sweating fever","pyrexia"],
     "Viral / Bacterial Fever", "General Physician", "Moderate"),
    (["cold","runny nose","sneezing","nasal congestion","blocked nose"],
     "Common Cold / Rhinitis", "General Physician", "Low"),
    (["cough","dry cough","persistent cough","coughing"],
     "Upper Respiratory Tract Infection", "General Physician", "Low"),
    (["sore throat","throat pain","difficulty swallowing","throat infection"],
     "Pharyngitis / Tonsillitis", "ENT", "Low"),
    (["fatigue","tiredness","weakness","lack of energy","exhausted"],
     "General Fatigue / Anaemia", "General Physician", "Low"),
    (["weight loss","losing weight","unintentional weight loss"],
     "Metabolic / Thyroid Disorder", "General Physician", "Moderate"),
    (["diabetes","blood sugar","sugar high","excessive thirst","frequent urination"],
     "Diabetes Mellitus", "General Physician", "Moderate"),
    (["thyroid","hyperthyroid","hypothyroid","thyroid swelling"],
     "Thyroid Disorder", "General Physician", "Moderate"),

    # GASTRO / ABDOMEN
    (["stomach pain","abdominal pain","belly pain","stomach ache","cramps"],
     "Gastritis / Peptic Ulcer", "General Physician", "Moderate"),
    (["nausea","vomiting","throwing up","feel sick"],
     "Gastroenteritis", "General Physician", "Low"),
    (["diarrhoea","loose stools","watery stool","frequent stools"],
     "Gastroenteritis / IBS", "General Physician", "Low"),
    (["constipation","no bowel movement","hard stools","bloating"],
     "Constipation / IBS", "General Physician", "Low"),
    (["heartburn","acid reflux","acidity","burning stomach","gerd"],
     "GERD / Acid Reflux", "General Physician", "Low"),
    (["jaundice","yellow skin","yellow eyes","liver","hepatitis"],
     "Hepatitis / Liver Disease", "General Physician", "High"),

    # ENT
    (["ear pain","earache","ear infection","hearing loss","ringing ear","tinnitus"],
     "Otitis Media / Tinnitus", "ENT", "Moderate"),
    (["sinus","sinusitis","facial pain","nasal drip","stuffy nose headache"],
     "Sinusitis", "ENT", "Low"),
    (["hoarse voice","voice change","loss of voice","hoarseness"],
     "Laryngitis", "ENT", "Low"),
    (["nosebleed","epistaxis","bleeding nose"],
     "Epistaxis", "ENT", "Moderate"),

    # DERMATOLOGY
    (["rash","skin rash","red spots","itchy skin","hives","urticaria"],
     "Allergic Dermatitis / Urticaria", "Dermatology", "Low"),
    (["acne","pimples","blackheads","whiteheads"],
     "Acne Vulgaris", "Dermatology", "Low"),
    (["eczema","atopic dermatitis","dry itchy skin","skin inflammation"],
     "Eczema", "Dermatology", "Low"),
    (["psoriasis","scaly skin","thick skin patches","silver scales"],
     "Psoriasis", "Dermatology", "Moderate"),
    (["fungal infection","ringworm","athlete foot","skin fungus","tinea"],
     "Fungal Skin Infection", "Dermatology", "Low"),
    (["wound","cut","bruise","skin injury","laceration"],
     "Skin Wound / Injury", "Dermatology", "Low"),
    (["hair loss","alopecia","bald","thinning hair"],
     "Alopecia / Hair Loss", "Dermatology", "Low"),

    # ORTHOPAEDIC
    (["back pain","lower back","spine pain","backache","lumbar pain"],
     "Lumbar Spondylosis / Disc Herniation", "Orthopaedic", "Moderate"),
    (["neck pain","cervical","stiff neck","neck stiffness"],
     "Cervical Spondylosis", "Orthopaedic", "Moderate"),
    (["knee pain","knee swelling","knee injury","knee stiffness"],
     "Knee Arthritis / Ligament Injury", "Orthopaedic", "Moderate"),
    (["joint pain","arthritis","swollen joints","painful joints"],
     "Osteoarthritis / Rheumatoid Arthritis", "Orthopaedic", "Moderate"),
    (["fracture","broken bone","bone pain","bone injury"],
     "Bone Fracture", "Orthopaedic", "High"),
    (["shoulder pain","frozen shoulder","shoulder stiffness"],
     "Shoulder Impingement / Frozen Shoulder", "Orthopaedic", "Moderate"),
    (["foot pain","heel pain","plantar fasciitis","ankle pain"],
     "Plantar Fasciitis / Ankle Sprain", "Orthopaedic", "Low"),

    # UROLOGY
    (["frequent urination","burning urination","painful urination","uti","urine infection"],
     "Urinary Tract Infection (UTI)", "Urology", "Moderate"),
    (["kidney stone","flank pain","side pain","blood in urine","hematuria"],
     "Nephrolithiasis (Kidney Stones)", "Urology", "High"),
    (["kidney pain","kidney infection","pyelonephritis"],
     "Kidney Infection", "Urology", "High"),
    (["prostate","difficulty passing urine","weak urine stream"],
     "Benign Prostatic Hyperplasia", "Urology", "Moderate"),

    # GYNAECOLOGY
    (["menstrual pain","period pain","dysmenorrhoea","painful periods","cramps period"],
     "Dysmenorrhoea / Endometriosis", "Gynaecology", "Moderate"),
    (["irregular periods","missed period","irregular menstrual","pcos"],
     "PCOS / Hormonal Imbalance", "Gynaecology", "Moderate"),
    (["vaginal discharge","vaginal infection","itching vaginal"],
     "Vaginal Infection / Vaginitis", "Gynaecology", "Moderate"),
    (["pregnancy","pregnant","morning sickness","missed period nausea"],
     "Pregnancy-related Symptoms", "Gynaecology", "Moderate"),

    # OPHTHALMOLOGY
    (["eye pain","eye redness","red eyes","conjunctivitis","pink eye"],
     "Conjunctivitis", "Ophthalmology", "Low"),
    (["blurred vision","vision loss","double vision","vision problem"],
     "Refractive Error / Optic Neuritis", "Ophthalmology", "High"),
    (["eye swelling","eyelid swelling","stye"],
     "Stye / Chalazion", "Ophthalmology", "Low"),

    # PAEDIATRICS
    (["child fever","baby fever","infant fever","child cough","child vomiting"],
     "Paediatric Fever / Infection", "Paediatrics", "Moderate"),
    (["child rash","baby rash","childhood rash","measles","chickenpox"],
     "Childhood Viral Exanthem", "Paediatrics", "Moderate"),

    # PSYCHIATRY
    (["depression","feeling sad","hopeless","no motivation","low mood"],
     "Depressive Disorder", "Psychiatry", "Moderate"),
    (["anxiety","panic attack","panic","excessive worry","nervousness"],
     "Anxiety Disorder", "Psychiatry", "Moderate"),
    (["insomnia","cant sleep","sleepless","sleep problem","sleep disorder"],
     "Insomnia / Sleep Disorder", "Psychiatry", "Low"),
    (["stress","burnout","overwhelmed","mental exhaustion"],
     "Stress / Burnout", "Psychiatry", "Low"),
]

SEVERITY_ADVICE = {
    "Emergency": {
        "urgency": "⚠️ This may be a medical emergency. Please call emergency services or go to the nearest ER immediately.",
        "should_visit": True,
    },
    "High": {
        "urgency": "You should see a doctor today. Do not delay medical attention.",
        "should_visit": True,
    },
    "Moderate": {
        "urgency": "Schedule an appointment with a specialist within the next few days.",
        "should_visit": True,
    },
    "Low": {
        "urgency": "Monitor your symptoms. Visit a doctor if they persist beyond 3–5 days.",
        "should_visit": False,
    },
}

CONDITION_ADVICE = {
    "Myocardial Infarction (Heart Attack)": "Call emergency services immediately. Chew an aspirin if available and not allergic. Do not drive yourself to the hospital.",
    "Acute Respiratory Distress": "Seek emergency care immediately. Sit upright and stay calm while waiting for help.",
    "Stroke": "Act FAST — call emergency services now. Note the time symptoms started as it is critical for treatment.",
    "Migraine": "Rest in a dark, quiet room. Stay hydrated and take prescribed pain relief. Track triggers to prevent future episodes.",
    "Viral / Bacterial Fever": "Rest well, stay hydrated, and monitor your temperature. Take paracetamol for comfort. Seek care if fever exceeds 39°C or lasts more than 3 days.",
    "Common Cold / Rhinitis": "Rest, stay hydrated, and use saline nasal drops. Most colds resolve in 7–10 days without medication.",
    "Gastritis / Peptic Ulcer": "Avoid spicy, fatty foods and alcohol. Eat small frequent meals. An antacid may provide temporary relief.",
    "Lumbar Spondylosis / Disc Herniation": "Apply warm/cold compress and rest. Gentle stretching exercises help. Avoid heavy lifting until evaluated.",
    "Urinary Tract Infection (UTI)": "Drink plenty of water. Avoid caffeine and alcohol. A doctor will likely prescribe antibiotics after urine culture.",
    "Depressive Disorder": "Reach out to a trusted person or mental health professional. Regular exercise, sleep, and social connection are important. You are not alone.",
    "Anxiety Disorder": "Practice slow breathing exercises. Limit caffeine. A mental health professional can offer effective therapy options.",
    "PCOS / Hormonal Imbalance": "Maintain a healthy diet and exercise routine. A gynaecologist will assess hormone levels and recommend treatment.",
    "Conjunctivitis": "Avoid touching your eyes. Use clean towels and wash hands frequently. Antibiotic drops may be needed for bacterial cases.",
    "Nephrolithiasis (Kidney Stones)": "Drink 2–3 litres of water daily. Avoid high-oxalate foods. Pain management and specialist evaluation are needed.",
}

DEFAULT_ADVICE = "Rest adequately and stay well-hydrated. Avoid self-medication. A doctor can provide an accurate diagnosis and appropriate treatment plan."


def analyse(symptoms_text, age="", gender=""):
    text = symptoms_text.lower()
    matched = []

    for keywords, condition, speciality, severity in KNOWLEDGE:
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            matched.append((score, condition, speciality, severity))

    # Sort by score descending
    matched.sort(key=lambda x: -x[0])

    if not matched:
        # Fallback generic response
        return {
            "severity": "Low",
            "possible_conditions": ["Unspecified Symptom Complex"],
            "recommended_speciality": "General Physician",
            "advice": "Your symptoms didn't match a specific pattern in our database. Please describe them in more detail or consult a General Physician for a thorough evaluation.",
            "urgency_message": "Visit a General Physician for a proper assessment.",
            "disclaimer": "This is not a medical diagnosis. Always consult a qualified doctor for accurate advice.",
        }

    # Determine overall severity (take highest)
    sev_order = ["Low", "Moderate", "High", "Emergency"]
    top_sev = max((m[3] for m in matched[:4]), key=lambda s: sev_order.index(s))

    conditions = list(dict.fromkeys([m[1] for m in matched[:4]]))  # deduplicate, keep order
    speciality = matched[0][2]

    advice = CONDITION_ADVICE.get(conditions[0], DEFAULT_ADVICE)

    # Age/gender adjustments
    try:
        age_int = int(age)
        if age_int < 12:
            speciality = "Paediatrics"
    except:
        pass

    sev_info = SEVERITY_ADVICE[top_sev]

    return {
        "severity": top_sev,
        "possible_conditions": conditions[:4],
        "recommended_speciality": speciality,
        "advice": advice,
        "urgency_message": sev_info["urgency"],
        "disclaimer": "This is not a medical diagnosis. Please consult a qualified doctor at Careon for accurate advice.",
    }


@symptom_bp.route("/symptom-checker", methods=["POST"])
def check_symptoms():
    data     = request.get_json() or {}
    symptoms = data.get("symptoms", "").strip()
    age      = data.get("age", "").strip()
    gender   = data.get("gender", "").strip()

    if not symptoms:
        return jsonify({"error": "Please describe your symptoms."}), 400

    result = analyse(symptoms, age, gender)
    return jsonify(result)
