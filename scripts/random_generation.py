import requests
import random
import time

FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSfDmP6XbllPDm7BerLxu06NVjPhuEtFcGTIPVOcxI3jnIu4jg/formResponse"

# -------- BASIC FIELDS -------- #

names = ["Rahul", "Aman", "Priya", "Sneha", "Arjun", "Neha"]

def random_name():
    return random.choice(names)

def age_group():
    return random.choice(["Below 18", "18-20", "21-25", "25 above"])

def occupation():
    return random.choice(["student", "Working Professional", "others"])

def coping():
    return random.choice([
        "Talk to someone",
        "keep things to myself",
        "Distract myself (music, phone, gaming, etc.)",
        "Sleep / avoid the situation",
        "I’m not sure"
    ])

# -------- PERSONALITY PROFILES -------- #

profiles = {
    "happy": {
        "negative_range": (1, 2),
        "positive_range": (4, 5)
    },
    "stressed": {
        "negative_range": (4, 5),
        "positive_range": (1, 2)
    },
    "neutral": {
        "negative_range": (2, 4),
        "positive_range": (2, 4)
    },
    "mixed": {
        "negative_range": (1, 5),
        "positive_range": (1, 5)
    }
}

def pick_profile():
    return random.choice(list(profiles.values()))

def rating(range_tuple):
    return str(random.randint(range_tuple[0], range_tuple[1]))

# -------- MAIN LOOP -------- #

for i in range(18):

    profile = pick_profile()

    data = {
        "entry.2001764355": random_name(),
        "entry.304423809": age_group(),
        "entry.50541270": occupation(),
        "entry.830630875": coping(),
    }

    negative_entries = [
        "entry.1863071502","entry.452737877","entry.936323783",
        "entry.1976061729","entry.1784843607","entry.397059999",
        "entry.1942247397","entry.2042253959","entry.1859650994",
        "entry.1145322533","entry.1890995798","entry.487219424"
    ]

    positive_entries = [
        "entry.1157128188","entry.1669109652","entry.28538265",
        "entry.731687810","entry.1635111901","entry.666673049",
        "entry.1192827774","entry.734706598","entry.211392504",
        "entry.769802008","entry.2112168750","entry.524664673",
        "entry.1921284466","entry.2093362483","entry.1890852714",
        "entry.396497431","entry.1718405481","entry.1778416188",
        "entry.210579488"
    ]

    # fill ratings based on profile
    for key in negative_entries:
        data[key] = rating(profile["negative_range"])

    for key in positive_entries:
        data[key] = rating(profile["positive_range"])

    requests.post(FORM_URL, data=data)
    print(f"Submitted {i+1}")

    time.sleep(random.uniform(1, 2))