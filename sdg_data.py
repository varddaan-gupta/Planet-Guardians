"""Static game data: the 17 SDGs with quiz questions, ranks, avatars, and
achievements (now grouped into categories for the Achievements page)."""

SDGS = [
    {"id": 1, "name": "No Poverty", "color": "#E5243B", "emoji": "🚫", "questions": [
        {"q": "What is the primary aim of SDG 1: No Poverty?",
         "options": ["End poverty in all its forms everywhere", "Increase global tourism",
                     "Reduce internet costs", "Expand stock markets"], "correct": 0},
        {"q": "Which of these is an example of a social protection system that helps reduce poverty?",
         "options": ["Banning small businesses", "Unemployment insurance and pensions",
                     "Luxury tax on yachts only", "Increasing airport fees"], "correct": 1},
        {"q": "Micro-finance and small loans mainly help fight poverty by...",
         "options": ["Replacing national currencies", "Reducing minimum wage laws",
                     "Giving people with low income access to capital to start businesses",
                     "Eliminating all bank fees"], "correct": 2},
    ]},
    {"id": 2, "name": "Zero Hunger", "color": "#DDA63A", "emoji": "🌾", "questions": [
        {"q": "SDG 2 aims to end hunger and achieve...",
         "options": ["Higher meat consumption everywhere", "Food security and improved nutrition",
                     "Global fast-food expansion", "Fewer farms worldwide"], "correct": 1},
        {"q": "Which farming approach best supports sustainable agriculture under SDG 2?",
         "options": ["Clearing all forests for single-crop farms", "Overusing pesticides without limits",
                     "Practices that maintain ecosystems and strengthen climate resilience",
                     "Abandoning small-scale farmers"], "correct": 2},
        {"q": "Food loss and waste reduction contributes to Zero Hunger mainly by...",
         "options": ["Making more food available without producing more", "Increasing food prices",
                     "Reducing farmland", "Banning food imports"], "correct": 0},
    ]},
    {"id": 3, "name": "Good Health & Well-being", "color": "#4C9F38", "emoji": "❤️", "questions": [
        {"q": "SDG 3 focuses on ensuring healthy lives and promoting...",
         "options": ["Only hospital construction", "Pharmaceutical company profits",
                     "Well-being for all at all ages", "Reduced vaccination"], "correct": 2},
        {"q": "Universal Health Coverage (UHC), a target under SDG 3, means...",
         "options": ["Only wealthy people get healthcare",
                     "Everyone can access needed health services without financial hardship",
                     "Health insurance is banned", "Hospitals become private only"], "correct": 1},
        {"q": "Which of these most directly reduces maternal and child mortality?",
         "options": ["Reducing school enrollment", "Cutting road infrastructure",
                     "Access to skilled health care during pregnancy and birth",
                     "Limiting food supply"], "correct": 2},
    ]},
    {"id": 4, "name": "Quality Education", "color": "#C5192D", "emoji": "📚", "questions": [
        {"q": "SDG 4 aims to ensure inclusive, equitable quality education and promote...",
         "options": ["Only university-level education", "Lifelong learning opportunities for all",
                     "Education exclusively for boys", "Reduced literacy programs"], "correct": 1},
        {"q": "Which barrier does SDG 4 specifically try to remove?",
         "options": ["Access to the internet", "Weekend school breaks",
                     "Gender and economic disparities in access to education",
                     "School uniforms"], "correct": 2},
        {"q": "Why is girls' education highlighted as a key target in SDG 4?",
         "options": ["Because boys don't need to attend school",
                     "Because gender gaps in education access still exist in many regions",
                     "Because it decreases economic growth", "Because it's unrelated to development"],
         "correct": 1},
    ]},
    {"id": 5, "name": "Gender Equality", "color": "#FF3A21", "emoji": "⚖️", "questions": [
        {"q": "SDG 5 seeks to achieve gender equality and empower...",
         "options": ["Only men", "Corporations", "All women and girls", "Governments only"], "correct": 2},
        {"q": "Which of these supports SDG 5's targets?",
         "options": ["Equal pay for equal work", "Restricting women from voting",
                     "Limiting women's property rights", "Banning women from education"], "correct": 0},
        {"q": "Ending harmful practices like child marriage is a target under...",
         "options": ["SDG 9: Industry", "SDG 5: Gender Equality", "SDG 11: Cities",
                     "SDG 17: Partnerships"], "correct": 1},
    ]},
    {"id": 6, "name": "Clean Water & Sanitation", "color": "#26BDE2", "emoji": "💧", "questions": [
        {"q": "SDG 6 aims to ensure availability and sustainable management of...",
         "options": ["Oil reserves", "Mining resources", "Water and sanitation for all",
                     "Timber supplies"], "correct": 2},
        {"q": "Which practice helps achieve SDG 6 in water-scarce regions?",
         "options": ["Dumping industrial waste in rivers",
                     "Efficient water use and reducing pollution of water sources",
                     "Increasing water leaks", "Ignoring wastewater treatment"], "correct": 1},
        {"q": "Access to a safely managed drinking water source means water that is...",
         "options": ["Bottled only", "Imported from other countries",
                     "Boiled for one hour before storage",
                     "Free from contamination and available when needed"], "correct": 3},
    ]},
    {"id": 7, "name": "Affordable & Clean Energy", "color": "#FCC30B", "emoji": "⚡", "questions": [
        {"q": "SDG 7 promotes access to affordable, reliable, sustainable, and...",
         "options": ["Only coal-based energy", "Modern energy for all",
                     "Energy for wealthy nations only", "Reduced electricity access"], "correct": 1},
        {"q": "Which of these is a renewable energy source supporting SDG 7?",
         "options": ["Coal", "Natural gas", "Solar power", "Crude oil"], "correct": 2},
        {"q": "Improving energy efficiency helps SDG 7 by...",
         "options": ["Increasing fuel consumption", "Reducing the energy needed to do the same work",
                     "Making energy more expensive", "Removing electricity access"], "correct": 1},
    ]},
    {"id": 8, "name": "Decent Work & Economic Growth", "color": "#A21942", "emoji": "💼", "questions": [
        {"q": "SDG 8 promotes sustained economic growth and...",
         "options": ["Child labor expansion", "Reduced job safety standards",
                     "Full and productive employment with decent work for all", "Forced labor"],
         "correct": 2},
        {"q": "Which of these reflects 'decent work' under SDG 8?",
         "options": ["Fair wages, safety, and workers' rights", "Unlimited unpaid overtime",
                     "No workplace safety regulations", "Child labor in factories"], "correct": 0},
        {"q": "Youth unemployment is a concern under SDG 8 because...",
         "options": ["It has no economic effect",
                     "It represents underused potential and can affect long-term stability",
                     "It boosts GDP directly", "It only affects retirees"], "correct": 1},
    ]},
    {"id": 9, "name": "Industry, Innovation & Infrastructure", "color": "#FD6925", "emoji": "🏗️",
     "questions": [
        {"q": "SDG 9 focuses on resilient infrastructure and inclusive, sustainable...",
         "options": ["Deforestation", "Industrialization and innovation",
                     "Reduced internet access", "Colonization"], "correct": 1},
        {"q": "Which of these supports SDG 9 in developing regions?",
         "options": ["Investment in reliable transport and communication infrastructure",
                     "Removing all factories", "Banning research funding",
                     "Limiting technology access"], "correct": 0},
        {"q": "Why is innovation important to sustainable development?",
         "options": ["It always increases pollution", "It has no connection to sustainability",
                     "It can create solutions that use fewer resources or cut emissions",
                     "It only benefits large corporations"], "correct": 2},
    ]},
    {"id": 10, "name": "Reduced Inequalities", "color": "#DD1367", "emoji": "📉", "questions": [
        {"q": "SDG 10 aims to reduce inequality...",
         "options": ["Only within one country", "Within and among countries",
                     "Between animal species", "In sports competitions only"], "correct": 1},
        {"q": "Which policy could help reduce income inequality, per SDG 10?",
         "options": ["Removing minimum wage laws", "Reducing access to education",
                     "Progressive taxation and social protection policies",
                     "Restricting migration entirely"], "correct": 2},
        {"q": "SDG 10 also addresses inequality related to...",
         "options": ["Only nationality", "Only gender",
                     "Age, disability, race, origin, religion, and economic status", "Only age"],
         "correct": 2},
    ]},
    {"id": 11, "name": "Sustainable Cities & Communities", "color": "#FD9D24", "emoji": "🏙️",
     "questions": [
        {"q": "SDG 11 aims to make cities and settlements inclusive, safe, resilient, and...",
         "options": ["Car-dependent", "Sustainable", "Exclusively industrial", "Unplanned"],
         "correct": 1},
        {"q": "Which of these supports sustainable urban development?",
         "options": ["Unlimited urban sprawl with no planning",
                     "Affordable housing and accessible public transport", "Removing public parks",
                     "Eliminating public transit"], "correct": 1},
        {"q": "Reducing a city's environmental impact per person often involves...",
         "options": ["More landfills without recycling",
                     "Better waste management and green public spaces",
                     "Eliminating recycling programs", "Ignoring air quality"], "correct": 1},
    ]},
    {"id": 12, "name": "Responsible Consumption & Production", "color": "#BF8B2E", "emoji": "♻️",
     "questions": [
        {"q": "SDG 12 aims to ensure sustainable consumption and...",
         "options": ["Higher waste generation", "Production patterns", "Reduced recycling",
                     "Increased single-use plastics"], "correct": 1},
        {"q": "Which action supports responsible consumption?",
         "options": ["Buying more than needed and discarding excess",
                     "Avoiding all product labeling", "Reducing food waste and recycling materials",
                     "Increasing packaging waste"], "correct": 2},
        {"q": "A 'circular economy' approach relevant to SDG 12 focuses on...",
         "options": ["Using a product once and discarding it",
                     "Reusing and recycling materials to minimize waste",
                     "Extracting more raw materials without limits", "Ignoring product lifecycles"],
         "correct": 1},
    ]},
    {"id": 13, "name": "Climate Action", "color": "#3F7E44", "emoji": "🌍", "questions": [
        {"q": "SDG 13 calls for urgent action to combat...",
         "options": ["Space exploration costs", "Currency exchange rates",
                     "Climate change and its impacts", "Internet regulation"], "correct": 2},
        {"q": "Which of these reduces greenhouse gas emissions, supporting SDG 13?",
         "options": ["Switching to renewable energy sources", "Increasing fossil fuel subsidies",
                     "Deforestation", "Burning more coal"], "correct": 0},
        {"q": "Climate adaptation refers to...",
         "options": ["Ignoring rising sea levels",
                     "Adjusting practices and systems to reduce harm from climate impacts",
                     "Stopping all weather monitoring", "Reducing scientific research"], "correct": 1},
    ]},
    {"id": 14, "name": "Life Below Water", "color": "#0A97D9", "emoji": "🐠", "questions": [
        {"q": "SDG 14 focuses on conserving and sustainably using oceans, seas, and...",
         "options": ["Deserts", "Marine resources", "Mountain ranges", "Urban rivers only"],
         "correct": 1},
        {"q": "Which practice threatens marine ecosystems addressed by SDG 14?",
         "options": ["Marine protected areas", "Sustainable fishing quotas",
                     "Overfishing and ocean pollution", "Coral reef conservation"], "correct": 2},
        {"q": "Reducing plastic pollution in oceans supports SDG 14 by...",
         "options": ["Protecting marine life from harm and habitat damage",
                     "Increasing microplastic ingestion by wildlife",
                     "Expanding landfill sites in the sea", "Encouraging illegal dumping"],
         "correct": 0},
    ]},
    {"id": 15, "name": "Life on Land", "color": "#56C02B", "emoji": "🌳", "questions": [
        {"q": "SDG 15 aims to protect, restore, and promote sustainable use of...",
         "options": ["Ocean floors only", "Terrestrial ecosystems and forests", "Urban skyscrapers",
                     "Space stations"], "correct": 1},
        {"q": "Which activity contributes to land degradation, which SDG 15 tries to combat?",
         "options": ["Reforestation projects", "Wildlife protection laws",
                     "Deforestation and unsustainable farming practices", "Soil conservation"],
         "correct": 2},
        {"q": "Protecting biodiversity matters under SDG 15 because...",
         "options": ["Biodiversity has no impact on humans",
                     "Ecosystems provide services like clean air, water, and food security",
                     "It only affects zoos", "It increases desertification"], "correct": 1},
    ]},
    {"id": 16, "name": "Peace, Justice & Strong Institutions", "color": "#00689D", "emoji": "🕊️",
     "questions": [
        {"q": "SDG 16 promotes peaceful, inclusive societies, access to justice, and...",
         "options": ["Unchecked corruption", "Effective, accountable institutions",
                     "Reduced legal rights", "Weakened rule of law"], "correct": 1},
        {"q": "Which of these reflects a target under SDG 16?",
         "options": ["Reducing corruption and bribery", "Expanding organized crime",
                     "Reducing government transparency", "Limiting freedom of information"],
         "correct": 0},
        {"q": "Access to justice under SDG 16 means...",
         "options": ["Only wealthy people can use courts", "Laws apply differently based on income",
                     "Everyone can seek legal remedies fairly, regardless of status",
                     "Courts are closed to the public"], "correct": 2},
    ]},
    {"id": 17, "name": "Partnerships for the Goals", "color": "#19486A", "emoji": "🤝", "questions": [
        {"q": "SDG 17 emphasizes strengthening implementation and revitalizing...",
         "options": ["Trade wars", "Global partnerships for sustainable development",
                     "Isolationist policies", "Reduced international cooperation"], "correct": 1},
        {"q": "Which of these is an example of a partnership supporting SDG 17?",
         "options": ["Countries refusing all foreign aid",
                     "Countries and organizations sharing technology and resources to meet the SDGs",
                     "Blocking data sharing between nations", "Cutting all international agreements"],
         "correct": 1},
        {"q": "Why is international cooperation considered vital for achieving the SDGs?",
         "options": ["Because each country can solve every goal alone",
                     "Because SDGs only apply to one country",
                     "Many challenges like climate change and inequality cross national borders",
                     "Because global issues don't require coordination"], "correct": 2},
    ]},
]

# ---------------------------------------------------------------------------
# Ranks / levels
# ---------------------------------------------------------------------------
RANKS = [
    {"name": "Seedling", "min": 0, "icon": "🌱"},
    {"name": "Sprout", "min": 60, "icon": "🌿"},
    {"name": "Grower", "min": 150, "icon": "🍃"},
    {"name": "Changemaker", "min": 280, "icon": "🌾"},
    {"name": "Guardian", "min": 430, "icon": "🛡️"},
    {"name": "Planet Guardian", "min": 600, "icon": "🌍"},
]


def rank_for(xp):
    current = RANKS[0]
    for r in RANKS:
        if xp >= r["min"]:
            current = r
    idx = RANKS.index(current)
    nxt = RANKS[idx + 1] if idx + 1 < len(RANKS) else None
    return current, nxt


def level_number(xp):
    """A simple numeric level shown alongside the rank name, e.g. 'Level 8'.
    Every 50 XP within the current rank band adds a level, so leveling feels
    continuous rather than only changing at rank-up moments."""
    current, _ = rank_for(xp)
    return 1 + (xp - current["min"]) // 50 + RANKS.index(current) * 3


# ---------------------------------------------------------------------------
# Avatars (stylized icon badges -- no external art assets required)
# ---------------------------------------------------------------------------
AVATARS = [
    {"id": "eco", "name": "Eco Guardian", "emoji": "🌿", "color": "#3FA796"},
    {"id": "ocean", "name": "Ocean Guardian", "emoji": "🌊", "color": "#0A97D9"},
    {"id": "forest", "name": "Forest Guardian", "emoji": "🌳", "color": "#56C02B"},
    {"id": "energy", "name": "Energy Guardian", "emoji": "⚡", "color": "#FCC30B"},
    {"id": "nature", "name": "Nature Guardian", "emoji": "🦋", "color": "#B18CF2"},
    {"id": "peace", "name": "Peace Guardian", "emoji": "🕊️", "color": "#5BA8D6"},
]


def avatar_by_id(avatar_id):
    return next((a for a in AVATARS if a["id"] == avatar_id), AVATARS[0])


# ---------------------------------------------------------------------------
# Achievements (grouped into categories for the Achievements page)
# ---------------------------------------------------------------------------
ACHIEVEMENTS = [
    {"id": "first_mission", "name": "Mission Rookie", "icon": "🚩", "category": "Mission",
     "desc": "Complete your first mission.",
     "check": lambda p: len(p.get("completed", {})) >= 1},
    {"id": "halfway", "name": "Halfway There", "icon": "🧭", "category": "SDG",
     "desc": "Complete 9 of the 17 SDGs.",
     "check": lambda p: len(p.get("completed", {})) >= 9},
    {"id": "full_world", "name": "World Changer", "icon": "🏆", "category": "SDG",
     "desc": "Complete all 17 SDGs.",
     "check": lambda p: len(p.get("completed", {})) >= 17},
    {"id": "sdg_explorer", "name": "SDG Explorer", "icon": "🗺️", "category": "SDG",
     "desc": "Complete quizzes for 5 different SDGs.",
     "check": lambda p: len(p.get("completed", {})) >= 5},
    {"id": "perfect_score", "name": "Perfect Score", "icon": "💯", "category": "Mission",
     "desc": "Score 100% on a Classic Quiz.",
     "check": lambda p: p.get("had_perfect", False)},
    {"id": "mission_expert", "name": "Mission Expert", "icon": "🎯", "category": "Mission",
     "desc": "Complete 10 missions.",
     "check": lambda p: len(p.get("completed", {})) >= 10},
    {"id": "streak", "name": "Streak Master", "icon": "🔥", "category": "Consistency",
     "desc": "Answer 5 questions correctly in a row.",
     "check": lambda p: p.get("best_streak", 0) >= 5},
    {"id": "ai_explorer", "name": "AI Explorer", "icon": "🤖", "category": "AI Quiz",
     "desc": "Answer your first AI-generated question.",
     "check": lambda p: p.get("ai_questions_answered", 0) >= 1},
    {"id": "ai_regular", "name": "AI Regular", "icon": "🧠", "category": "AI Quiz",
     "desc": "Answer 10 AI-generated questions.",
     "check": lambda p: p.get("ai_questions_answered", 0) >= 10},
    {"id": "reflective_thinker", "name": "Reflective Thinker", "icon": "🪞", "category": "Learning",
     "desc": "Get 3 strong-rated Field Reflections.",
     "check": lambda p: p.get("good_reflections", 0) >= 3},
    {"id": "high_scorer", "name": "High Scorer", "icon": "⭐", "category": "Learning",
     "desc": "Reach 500 total XP.",
     "check": lambda p: p.get("xp", 0) >= 500},
    {"id": "quiz_genius", "name": "Quiz Genius", "icon": "🧩", "category": "Learning",
     "desc": "Answer 20 questions correctly in total.",
     "check": lambda p: p.get("total_correct", 0) >= 20},
    {"id": "daily_3", "name": "Three-Day Streak", "icon": "📅", "category": "Consistency",
     "desc": "Log in 3 days in a row.",
     "check": lambda p: p.get("login_streak", 0) >= 3},
    {"id": "daily_7", "name": "Consistency Champion", "icon": "🗓️", "category": "Consistency",
     "desc": "Log in 7 days in a row.",
     "check": lambda p: p.get("login_streak", 0) >= 7},
    {"id": "collector", "name": "Collector", "icon": "🎁", "category": "Mission",
     "desc": "Collect 5 rewards.",
     "check": lambda p: p.get("rewards_collected", 0) >= 5},
    {"id": "sustainability_master", "name": "Sustainability Master", "icon": "👑", "category": "SDG",
     "desc": "Reach the Planet Guardian rank.",
     "check": lambda p: p.get("xp", 0) >= 600},
]

ACHIEVEMENT_CATEGORIES = ["SDG", "Mission", "AI Quiz", "Learning", "Consistency"]


def check_new_badges(profile):
    """Mutates profile['badges'] in place, returns list of newly earned
    achievement dicts. Also grants a small coin bonus per badge."""
    earned = []
    badges = profile.setdefault("badges", [])
    for a in ACHIEVEMENTS:
        if a["id"] not in badges and a["check"](profile):
            badges.append(a["id"])
            profile["coins"] = profile.get("coins", 0) + 50
            earned.append(a)
    return earned