"""Small, explicit vocabulary for the non-AI skill comparison."""

import re
import unicodedata


SKILL_ALIASES = {
    "Python": ("python", "بايثون"),
    "Django": ("django", "دجانغو", "جانغو"),
    "JavaScript": ("javascript", "java script", "جافاسكريبت", "جافا سكريبت"),
    "HTML": ("html",),
    "CSS": ("css",),
    "Bootstrap": ("bootstrap", "بوتستراب"),
    "React": ("react", "ريأكت", "ري اكت"),
    "TypeScript": ("typescript", "تايب سكريبت"),
    "Node.js": ("node.js", "nodejs", "نود جي اس"),
    "SQL": ("sql", "اس كيو ال"),
    "PostgreSQL": ("postgresql", "postgres", "بوستغرس"),
    "MySQL": ("mysql", "ماي اس كيو ال"),
    "Git": ("git", "غيت"),
    "Docker": ("docker", "دوكر"),
    "AWS": ("aws",),
    "REST API": ("rest api", "restful api"),
    "API": ("api", "واجهات برمجة التطبيقات"),
    "Testing": ("testing", "اختبار البرمجيات", "اختبارات البرمجيات"),
    "Figma": ("figma", "فيغما"),
    "Excel": ("excel", "إكسل", "اكسل"),
    "Communication": ("communication", "التواصل", "تواصل"),
    "Leadership": ("leadership", "القيادة", "قيادة"),
    "Machine learning": ("machine learning", "تعلم الآلة", "تعلم الالة"),
    "Data analysis": ("data analysis", "تحليل البيانات"),
}


def normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", text)
    text = text.translate(str.maketrans("أإآى", "اااي"))
    return re.sub(r"\s+", " ", text)


def extract_skills(text):
    normalized = normalize(text)
    found = []
    for skill, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            term = normalize(alias)
            conjunction = "و?" if re.search(r"[\u0621-\u064a]", term) else ""
            pattern = r"(?<!\w)" + conjunction + re.escape(term) + r"(?!\w)"
            for match in re.finditer(pattern, normalized):
                preceding = normalized[max(0, match.start() - 38):match.start()]
                # A literal mention of missing experience is not evidence of a skill.
                if re.search(r"(?:\bno (?:experience|knowledge) (?:with|in|of)\s*|\bwithout\s*|\bلا (?:املك|امتلك|اجيد|اعرف)\s*|\bبدون\s*)$", preceding):
                    continue
                found.append(skill)
                break
            if skill in found:
                break
    # REST API includes the generic API acronym, so keep only the specific skill.
    if "REST API" in found and "API" in found:
        generic_mentions = re.sub(r"(?<!\w)rest(?:ful)? api(?!\w)", "", normalized)
        if not re.search(r"(?<!\w)api(?!\w)", generic_mentions):
            found.remove("API")
    return found


def compare_skills(resume, job):
    required = extract_skills(job)
    present = set(extract_skills(resume))
    matched = [skill for skill in required if skill in present]
    missing = [skill for skill in required if skill not in present]
    score = round(100 * len(matched) / len(required)) if required else 0
    return score, matched, missing
