from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.core.authorized_students import AUTHORIZED_STUDENTS, is_authorized_student_user
from app.core.security import hash_password
from app.models import (
    AIConfiguration,
    AcademicBatch,
    Achievement,
    ActivityCategory,
    AuditLog,
    Department,
    Evaluation,
    Event,
    EventAllocation,
    EventApplication,
    EventCategory,
    EventInvitation,
    Faculty,
    Notification,
    Permission,
    Role,
    Semester,
    Skill,
    SkillCategory,
    Student,
    StudentActivity,
    StudentSkill,
    Team,
    TeamMember,
    User,
    UserRole,
    VerificationHistory,
)

TECH_EVENT_CATEGORIES = [
    "Hackathons", "CTF", "Cybersecurity", "Ethical Hacking", "Coding", "Programming",
    "Paper Presentation", "Project Expo", "AI/ML", "Data Science", "Robotics", "IoT",
    "Web Development", "App Development", "UI/UX", "Cloud Computing", "DevOps", "Database",
    "Networking", "Technical Quiz", "Research", "Innovation Challenges", "Open Source",
    "Hardware Design", "Technical Workshops",
]

NON_TECH_EVENT_CATEGORIES = [
    "Cricket", "Football", "Volleyball", "Basketball", "Badminton", "Chess", "Athletics",
    "Dance", "Singing", "Music", "Drama", "Theatre", "Photography", "Drawing", "Painting",
    "Debate", "Public Speaking", "Essay Writing", "Creative Writing", "Leadership",
    "Event Management", "Entrepreneurship", "Volunteering", "NSS", "NCC", "Social Service",
    "Cultural Events", "Environmental Activities",
]

TECH_SKILLS = [
    ("Python", "Programming & CS"),
    ("Java", "Programming & CS"),
    ("C++", "Programming & CS"),
    ("TypeScript", "Programming & CS"),
    ("Web Development", "Software Engineering"),
    ("React", "Software Engineering"),
    ("FastAPI", "Software Engineering"),
    ("App Development", "Software Engineering"),
    ("UI/UX", "Design & Product"),
    ("Artificial Intelligence", "AI & Data"),
    ("Machine Learning", "AI & Data"),
    ("Data Science", "AI & Data"),
    ("Database Management", "AI & Data"),
    ("Cybersecurity", "Security & Infra"),
    ("Ethical Hacking", "Security & Infra"),
    ("Web Exploitation", "Security & Infra"),
    ("Cryptography", "Security & Infra"),
    ("Reverse Engineering", "Security & Infra"),
    ("Digital Forensics", "Security & Infra"),
    ("Cloud Computing", "Security & Infra"),
    ("DevOps", "Security & Infra"),
    ("Networking", "Security & Infra"),
    ("Robotics", "Hardware & IoT"),
    ("IoT", "Hardware & IoT"),
]

NON_TECH_SKILLS = [
    ("Leadership", "Leadership & Soft Skills"),
    ("Communication", "Leadership & Soft Skills"),
    ("Public Speaking", "Leadership & Soft Skills"),
    ("Teamwork", "Leadership & Soft Skills"),
    ("Event Management", "Leadership & Soft Skills"),
    ("Entrepreneurship", "Leadership & Soft Skills"),
    ("Debate", "Arts & Expression"),
    ("Writing", "Arts & Expression"),
    ("Photography", "Arts & Expression"),
    ("Music", "Arts & Expression"),
    ("Dance", "Arts & Expression"),
    ("Sports", "Sports & Athletics"),
    ("Chess", "Sports & Athletics"),
    ("Volunteering", "Community"),
]


def seed_database(db: Session) -> None:
    """Idempotent seed for roles, categories, skills, departments, AI config, and clearly labeled DEMO users/data."""
    # Roles: strictly THREE primary roles (STUDENT, FACULTY, ADMIN). NO HOD role.
    role_map = {}
    for rname, desc in [
        ("STUDENT", "Student portal user"),
        ("FACULTY", "Faculty verifier, event organizer, and allocator"),
        ("ADMIN", "Platform administrator"),
    ]:
        role = db.query(Role).filter(Role.name == rname).first()
        if not role:
            role = Role(name=rname, description=desc)
            db.add(role)
            db.flush()
        role_map[rname] = role

    # Permissions
    for code, desc in [
        ("activities:verify", "Verify student activities"),
        ("skills:verify", "Verify student skills"),
        ("events:manage", "Create and manage events"),
        ("matching:run", "Run AI candidate matching"),
        ("allocations:manage", "Manage teams and event allocations"),
        ("admin:configure", "Manage platform configuration and users"),
    ]:
        if not db.query(Permission).filter(Permission.code == code).first():
            db.add(Permission(code=code, description=desc))

    # AI Configuration default weights
    if not db.query(AIConfiguration).filter(AIConfiguration.key == "default").first():
        db.add(
            AIConfiguration(
                key="default",
                weight_experience=0.40,
                weight_skills=0.25,
                weight_achievements=0.20,
                weight_recency=0.10,
                weight_reliability=0.05,
                min_match_threshold=0.20,
                enable_dean_verified_status=True,
                model_name="sti-hybrid-semantic-v1",
                change_history=[
                    {
                        "timestamp": date.today().isoformat(),
                        "actor": "system",
                        "summary": "Initialized default STI matching weights (40/25/20/10/5).",
                    }
                ],
            )
        )

    # Departments
    dept_map = {}
    for code, name, desc in [
        ("CSE", "Computer Science & Engineering", "Computing, AI, Systems, and Software"),
        ("IT", "Information Technology", "Web, Cloud, Data, and Enterprise Systems"),
        ("CYB", "Cybersecurity", "Network Defense, Cryptography, and Ethical Hacking"),
        ("ECE", "Electronics & Communication", "Embedded Systems, IoT, and Robotics"),
        ("AIDS", "AI & Data Science", "Machine Learning, Analytics, and Applied AI"),
    ]:
        d = db.query(Department).filter(Department.code == code).first()
        if not d:
            d = Department(code=code, name=name, description=desc)
            db.add(d)
            db.flush()
        dept_map[code] = d

    # Batches & Semesters
    for bname, s, e in [("2023-2027", 2023, 2027), ("2024-2028", 2024, 2028), ("2025-2029", 2025, 2029)]:
        if not db.query(AcademicBatch).filter(AcademicBatch.name == bname).first():
            db.add(AcademicBatch(name=bname, start_year=s, end_year=e))

    for num in range(1, 9):
        if not db.query(Semester).filter(Semester.number == num).first():
            db.add(Semester(number=num, name=f"Semester {num}"))

    # Event & Activity Categories
    for cname in TECH_EVENT_CATEGORIES:
        if not db.query(EventCategory).filter(EventCategory.name == cname).first():
            db.add(EventCategory(name=cname, category_type="TECHNICAL"))
        if not db.query(ActivityCategory).filter(ActivityCategory.name == cname).first():
            db.add(ActivityCategory(name=cname, category_type="TECHNICAL"))

    for cname in NON_TECH_EVENT_CATEGORIES:
        if not db.query(EventCategory).filter(EventCategory.name == cname).first():
            db.add(EventCategory(name=cname, category_type="NON_TECHNICAL"))
        if not db.query(ActivityCategory).filter(ActivityCategory.name == cname).first():
            db.add(ActivityCategory(name=cname, category_type="NON_TECHNICAL"))

    # Skill Categories & Skills
    sc_map = {}
    for sname, stype in [
        ("Programming & CS", "TECHNICAL"),
        ("Software Engineering", "TECHNICAL"),
        ("Design & Product", "TECHNICAL"),
        ("AI & Data", "TECHNICAL"),
        ("Security & Infra", "TECHNICAL"),
        ("Hardware & IoT", "TECHNICAL"),
        ("Leadership & Soft Skills", "NON_TECHNICAL"),
        ("Arts & Expression", "NON_TECHNICAL"),
        ("Sports & Athletics", "NON_TECHNICAL"),
        ("Community", "NON_TECHNICAL"),
    ]:
        sc = db.query(SkillCategory).filter(SkillCategory.name == sname).first()
        if not sc:
            sc = SkillCategory(name=sname, category_type=stype)
            db.add(sc)
            db.flush()
        sc_map[sname] = sc

    skill_map = {}
    for sname, cname in TECH_SKILLS:
        sk = db.query(Skill).filter(Skill.name == sname).first()
        if not sk:
            sk = Skill(name=sname, category_id=sc_map[cname].id, category_type="TECHNICAL")
            db.add(sk)
            db.flush()
        skill_map[sname] = sk

    for sname, cname in NON_TECH_SKILLS:
        sk = db.query(Skill).filter(Skill.name == sname).first()
        if not sk:
            sk = Skill(name=sname, category_id=sc_map[cname].id, category_type="NON_TECHNICAL")
            db.add(sk)
            db.flush()
        skill_map[sname] = sk

    db.flush()

    # Check if demo accounts already exist
    if db.query(User).filter(User.email == "admin@sti.edu").first():
        sync_authorized_students(db)
        db.commit()
        return

    demo_pw = hash_password("Password123!")

    def make_user(email: str, name: str, role_name: str) -> User:
        u = User(
            email=email,
            full_name=name,
            password_hash=demo_pw,
            primary_role=role_name,
            is_active=True,
            is_email_verified=True,
            is_demo=True,
        )
        db.add(u)
        db.flush()
        db.add(UserRole(user_id=u.id, role_id=role_map[role_name].id))
        return u

    # Admin
    admin_user = make_user("admin@sti.edu", "Dr. Maya Krishnan", "ADMIN")

    # Faculty
    faculty_user = make_user("faculty@sti.edu", "Prof. Rajesh Verma", "FACULTY")
    fac = Faculty(
        user_id=faculty_user.id,
        employee_id="FAC-2021-014",
        department_id=dept_map["CSE"].id,
        designation="Associate Professor",
        specialization="Cybersecurity & Distributed Systems",
        is_approved=True,
    )
    db.add(fac)

    # Second faculty
    faculty2 = make_user("anita.rao@sti.edu", "Dr. Anita Rao", "FACULTY")
    db.add(
        Faculty(
            user_id=faculty2.id,
            employee_id="FAC-2022-028",
            department_id=dept_map["AIDS"].id,
            designation="Assistant Professor",
            specialization="Artificial Intelligence & Innovation",
            is_approved=True,
        )
    )

    # Demo Students (rich realistic diversity)
    students_seed = [
        {
            "email": "student@sti.edu",
            "name": "Aarav Nair",
            "reg": "SEC25IT001",
            "dept": "IT",
            "year": 3,
            "sec": "A",
            "cgpa": 9.1,
            "bio": "Cybersecurity researcher focused on CTF competitions, web exploitation, and digital forensics.",
            "skills": [
                ("Cybersecurity", "Expert", "Verified"),
                ("Ethical Hacking", "Advanced", "Verified"),
                ("Web Exploitation", "Expert", "Verified"),
                ("Cryptography", "Advanced", "Verified"),
                ("Python", "Advanced", "Verified"),
                ("Networking", "Advanced", "Verified"),
                ("Reverse Engineering", "Intermediate", "Self-Declared"),
            ],
            "activities": [
                ("National Inter-College CTF 2026", "TECHNICAL", "CTF", "CERT-In & IIT Madras", 35, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["Cybersecurity", "Web Exploitation"]),
                ("DEFCON Student Qualifier CTF", "TECHNICAL", "CTF", "CyberSec Guild", 90, "Top 10 Winner", "Faculty Verified", "Certificate Information Matched", ["Cryptography", "Reverse Engineering"]),
                ("Campus Zero-Day CTF Sprint", "TECHNICAL", "CTF", "STI Security Club", 140, "1st Place Winner", "Faculty Verified", "Evidence Verified", ["Ethical Hacking", "Networking"]),
                ("OWASP Web Security Workshop & Lab", "TECHNICAL", "Cybersecurity", "OWASP Chapter", 200, "2nd Place Winner", "Faculty Verified", "Certificate Information Matched", ["Web Exploitation", "Cybersecurity"]),
                ("Regional Threat Hunting CTF", "TECHNICAL", "CTF", "InfoSec India", 250, "Runner", "Faculty Verified", "Certificate Information Matched", ["Digital Forensics", "Networking"]),
                ("AI Guardrails Mini-Challenge", "TECHNICAL", "AI/ML", "STI Tech Forum", 18, "Participant", "Submitted", "Analysis Completed", ["Python", "Cybersecurity"]),
            ],
        },
        {
            "email": "diya.menon@sti.edu",
            "name": "Diya Menon",
            "reg": "SEC25IT014",
            "dept": "IT",
            "year": 3,
            "sec": "A",
            "cgpa": 9.3,
            "bio": "Full-stack builder and 6x hackathon winner passionate about AI products, React, and scalable APIs.",
            "skills": [
                ("Web Development", "Expert", "Verified"),
                ("React", "Expert", "Verified"),
                ("FastAPI", "Advanced", "Verified"),
                ("Python", "Expert", "Verified"),
                ("TypeScript", "Advanced", "Verified"),
                ("Machine Learning", "Advanced", "Verified"),
                ("UI/UX", "Intermediate", "Verified"),
                ("Public Speaking", "Advanced", "Self-Declared"),
            ],
            "activities": [
                ("Smart India Hackathon 2026", "TECHNICAL", "Hackathons", "Ministry of Education", 40, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["React", "FastAPI", "Machine Learning"]),
                ("FinTech Buildathon 2026", "TECHNICAL", "Hackathons", "Razorpay Dev", 85, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["Web Development", "Python"]),
                ("AI Product Sprint Hackathon", "TECHNICAL", "Hackathons", "Google Dev Group", 120, "Runner", "Faculty Verified", "Evidence Verified", ["Machine Learning", "TypeScript"]),
                ("Open Innovation 48h Hackathon", "TECHNICAL", "Hackathons", "STI Innovation Cell", 170, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["React", "UI/UX"]),
                ("Cloud Native Microservices Hack", "TECHNICAL", "Hackathons", "CNCF Student Chapter", 210, "Participant", "Faculty Verified", "Certificate Information Matched", ["FastAPI", "Cloud Computing"]),
                ("Full-Stack Coding Marathon", "TECHNICAL", "Coding", "ACM Chapter", 260, "Runner", "Faculty Verified", "Certificate Information Matched", ["Python", "Web Development"]),
            ],
        },
        {
            "email": "rohan.kulkarni@sti.edu",
            "name": "Rohan Kulkarni",
            "reg": "SEC25IT022",
            "dept": "IT",
            "year": 3,
            "sec": "B",
            "cgpa": 8.9,
            "bio": "Applied ML engineer specializing in NLP, computer vision, and competitive data science.",
            "skills": [
                ("Artificial Intelligence", "Expert", "Verified"),
                ("Machine Learning", "Expert", "Verified"),
                ("Data Science", "Advanced", "Verified"),
                ("Python", "Expert", "Verified"),
                ("Database Management", "Advanced", "Verified"),
                ("Digital Forensics", "Intermediate", "Self-Declared"),
            ],
            "activities": [
                ("Kaggle Campus ML Grand Prix", "TECHNICAL", "AI/ML", "Data Science Club", 45, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["Machine Learning", "Python"]),
                ("IEEE Paper on Explainable AI", "TECHNICAL", "Paper Presentation", "IEEE Student Branch", 110, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["Artificial Intelligence", "Data Science"]),
                ("Healthcare AI Hackathon", "TECHNICAL", "Hackathons", "MedTech Labs", 160, "Runner", "Faculty Verified", "Analysis Completed", ["Machine Learning", "Data Science"]),
            ],
        },
        {
            "email": "sneha.iyer@sti.edu",
            "name": "Sneha Iyer",
            "reg": "SEC25IT009",
            "dept": "IT",
            "year": 2,
            "sec": "A",
            "cgpa": 8.8,
            "bio": "Product designer and frontend engineer blending UI/UX craft with clear technical storytelling.",
            "skills": [
                ("UI/UX", "Expert", "Verified"),
                ("React", "Advanced", "Verified"),
                ("Web Development", "Advanced", "Verified"),
                ("Public Speaking", "Expert", "Verified"),
                ("Leadership", "Advanced", "Verified"),
                ("Communication", "Expert", "Self-Declared"),
            ],
            "activities": [
                ("UX Designathon 2026", "TECHNICAL", "UI/UX", "Design Collective", 50, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["UI/UX", "Web Development"]),
                ("National Inter-Varsity Debate", "NON_TECHNICAL", "Debate", "Literary Society", 75, "1st Place Winner", "Faculty Verified", "Evidence Verified", ["Public Speaking", "Debate"]),
                ("Annual Tech Expo Pitch", "TECHNICAL", "Project Expo", "STI E-Cell", 130, "Runner", "Faculty Verified", "Certificate Information Matched", ["Leadership", "Public Speaking"]),
            ],
        },
        {
            "email": "vikram.patel@sti.edu",
            "name": "Vikram Patel",
            "reg": "SEC25IT041",
            "dept": "IT",
            "year": 3,
            "sec": "B",
            "cgpa": 8.6,
            "bio": "Embedded systems, robotics, and network security enthusiast building resilient edge devices.",
            "skills": [
                ("Robotics", "Expert", "Verified"),
                ("IoT", "Advanced", "Verified"),
                ("C++", "Advanced", "Verified"),
                ("Networking", "Advanced", "Verified"),
                ("Reverse Engineering", "Advanced", "Verified"),
                ("Cloud Computing", "Intermediate", "Self-Declared"),
            ],
            "activities": [
                ("National Robotics Challenge", "TECHNICAL", "Robotics", "IIT Bombay Techfest", 60, "Runner", "Faculty Verified", "Certificate Information Matched", ["Robotics", "IoT", "C++"]),
                ("Firmware Reverse Engineering Lab", "TECHNICAL", "Cybersecurity", "STI Security Club", 95, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["Reverse Engineering", "Networking"]),
                ("Smart Campus IoT Hackathon", "TECHNICAL", "IoT", "Cisco ThingQbator", 150, "Participant", "Under Review", "Manual Review Required", ["IoT", "Networking"]),
            ],
        },
        {
            "email": "meera.das@sti.edu",
            "name": "Meera Das",
            "reg": "SEC25IT052",
            "dept": "IT",
            "year": 2,
            "sec": "B",
            "cgpa": 8.4,
            "bio": "Cultural lead, event organizer, and competitive debater active in NSS and campus leadership.",
            "skills": [
                ("Leadership", "Expert", "Verified"),
                ("Event Management", "Expert", "Verified"),
                ("Public Speaking", "Advanced", "Verified"),
                ("Communication", "Advanced", "Verified"),
                ("Volunteering", "Expert", "Verified"),
                ("Dance", "Advanced", "Self-Declared"),
                ("Photography", "Intermediate", "Self-Declared"),
            ],
            "activities": [
                ("State Youth Leadership Summit", "NON_TECHNICAL", "Leadership", "State Youth Council", 30, "1st Place Winner", "Faculty Verified", "Certificate Information Matched", ["Leadership", "Public Speaking"]),
                ("College Cultural Fest Coordination", "NON_TECHNICAL", "Event Management", "STI Student Council", 105, "1st Place Winner", "Faculty Verified", "Evidence Verified", ["Event Management", "Leadership"]),
                ("NSS Flood Relief Drive", "NON_TECHNICAL", "Volunteering", "NSS Unit", 180, "Participant", "Faculty Verified", "Certificate Information Matched", ["Volunteering", "Teamwork"]),
                ("Duplicate Test Submission", "NON_TECHNICAL", "Debate", "Campus Lit Club", 10, "Participant", "Resubmission Required", "Duplicate Suspected", ["Public Speaking"]),
            ],
        },
    ]

    created_students = []
    today = date.today()
    for sdata in students_seed:
        u = make_user(sdata["email"], sdata["name"], "STUDENT")
        st = Student(
            user_id=u.id,
            register_number=sdata["reg"],
            department_id=dept_map[sdata["dept"]].id,
            course="B.Tech",
            academic_year=sdata["year"],
            section=sdata["sec"],
            bio=sdata["bio"],
            cgpa=sdata["cgpa"],
            linkedin_url=f"https://linkedin.com/in/{sdata['reg'].lower()}",
            github_url=f"https://github.com/{sdata['reg'].lower()}",
            is_available=True,
        )
        db.add(st)
        db.flush()
        created_students.append((u, st))

        for sk_name, prof, vstatus in sdata["skills"]:
            if sk_name in skill_map:
                db.add(
                    StudentSkill(
                        student_id=st.id,
                        skill_id=skill_map[sk_name].id,
                        proficiency=prof,
                        verification_status=vstatus,
                        verified_by_user_id=faculty_user.id if vstatus == "Verified" else None,
                    )
                )

        for title, ctype, subcat, org, days_ago, ach, ostatus, aistatus, sdemo in sdata["activities"]:
            ev_date = today - timedelta(days=days_ago)
            act_cat = db.query(ActivityCategory).filter(ActivityCategory.name == subcat).first()
            act = StudentActivity(
                student_id=st.id,
                title=title,
                category_type=ctype,
                category_id=act_cat.id if act_cat else None,
                subcategory=subcat,
                organizer=org,
                event_date=ev_date,
                description=f"Verified participation record for {title} organized by {org}. (Demo dataset)",
                participation_type="Team" if "Hackathon" in subcat or "CTF" in subcat else "Individual",
                achievement=ach,
                skills_demonstrated=sdemo,
                external_url="https://example.edu/certificates/demo",
                official_status=ostatus,
                official_remarks="Verified against submitted certificate evidence." if "Verified" in ostatus else None,
                verified_by_user_id=faculty_user.id if "Verified" in ostatus else None,
                ai_status=aistatus,
                ai_confidence=0.88 if "Matched" in aistatus else 0.72,
                ai_analysis={
                    "ai_status": aistatus,
                    "confidence": 0.88 if "Matched" in aistatus else 0.72,
                    "flags": ["Potential duplicate detected."] if "Duplicate" in aistatus else [],
                    "recommendation": "Advisory only — faculty holds final approval authority.",
                },
                is_duplicate_suspected="Duplicate" in aistatus,
            )
            db.add(act)
            db.flush()

            db.add(
                VerificationHistory(
                    activity_id=act.id,
                    reviewer_user_id=faculty_user.id if "Verified" in ostatus else None,
                    reviewer_name=faculty_user.full_name if "Verified" in ostatus else "System",
                    reviewer_role="FACULTY" if "Verified" in ostatus else "STUDENT",
                    action=ostatus,
                    previous_status="Submitted",
                    new_status=ostatus,
                    remarks="Initial demo verification record." if "Verified" in ostatus else "Activity submitted by student.",
                )
            )
            if ostatus == "Faculty Verified":
                db.add(
                    Achievement(
                        student_id=st.id,
                        activity_id=act.id,
                        title=title,
                        category_type=ctype,
                        subcategory=subcat,
                        award_level=ach,
                        points=20.0,
                        achieved_date=ev_date,
                        is_verified=True,
                    )
                )

    # Demo Events
    events_seed = [
        {
            "title": "National CyberShield CTF 2026",
            "desc": "Inter-collegiate 24-hour Capture The Flag focused on Web Exploitation, Cryptography, Reverse Engineering, and Digital Forensics.",
            "ctype": "TECHNICAL",
            "sub": "CTF",
            "org": "STI Cybersecurity Center",
            "days_out": 18,
            "deadline_out": 10,
            "loc": "Security Lab Complex, Block C",
            "skills": ["Cybersecurity", "Web Exploitation", "Cryptography", "Reverse Engineering", "Networking"],
            "exp": "Prior CTF participation or verified cybersecurity labs strongly preferred.",
            "elig": "Open to IT students in Years 2-4.",
            "depts": ["IT"],
            "years": [2, 3, 4],
            "ptype": "Team",
            "min_t": 3,
            "max_t": 5,
            "pos": 15,
        },
        {
            "title": "STI Grand AI & Full-Stack Hackathon 2026",
            "desc": "36-hour product engineering hackathon building real-world AI-powered web and mobile solutions.",
            "ctype": "TECHNICAL",
            "sub": "Hackathons",
            "org": "STI Innovation & E-Cell",
            "days_out": 28,
            "deadline_out": 16,
            "loc": "Main Auditorium & Innovation Hub",
            "skills": ["React", "FastAPI", "Python", "Machine Learning", "UI/UX", "Public Speaking"],
            "exp": "Hands-on hackathon prototypes and full-stack or ML project experience.",
            "elig": "All engineering departments, Years 2-4.",
            "depts": [],
            "years": [2, 3, 4],
            "ptype": "Team",
            "min_t": 3,
            "max_t": 4,
            "pos": 20,
        },
        {
            "title": "Inter-University Leadership & Debate Cup",
            "desc": "Premier parliamentary debate and campus leadership showcase evaluating public speaking and policy reasoning.",
            "ctype": "NON_TECHNICAL",
            "sub": "Debate",
            "org": "STI Literary & Leadership Council",
            "days_out": 22,
            "deadline_out": 12,
            "loc": "Seminar Hall A",
            "skills": ["Public Speaking", "Debate", "Leadership", "Communication"],
            "exp": "Prior debate, anchoring, or leadership participation.",
            "elig": "Open to all students.",
            "depts": [],
            "years": [],
            "ptype": "Individual",
            "min_t": 1,
            "max_t": 1,
            "pos": 10,
        },
    ]

    created_events = []
    for ed in events_seed:
        ec = db.query(EventCategory).filter(EventCategory.name == ed["sub"]).first()
        ev = Event(
            title=ed["title"],
            description=ed["desc"],
            category_type=ed["ctype"],
            category_id=ec.id if ec else None,
            subcategory=ed["sub"],
            organizer=ed["org"],
            event_date=today + timedelta(days=ed["days_out"]),
            application_deadline=today + timedelta(days=ed["deadline_out"]),
            location=ed["loc"],
            required_skills=ed["skills"],
            required_experience=ed["exp"],
            eligibility_conditions=ed["elig"],
            department_restrictions=ed["depts"],
            academic_year_restrictions=ed["years"],
            participation_type=ed["ptype"],
            min_team_size=ed["min_t"],
            max_team_size=ed["max_t"],
            available_positions=ed["pos"],
            status="Published",
            created_by_user_id=faculty_user.id,
            is_demo=True,
        )
        db.add(ev)
        db.flush()
        created_events.append(ev)

    # Seed sample application, invitation, team, allocation, evaluation
    aarav_user, aarav_stu = created_students[0]
    diya_user, diya_stu = created_students[1]
    ctf_event, hack_event, debate_event = created_events

    db.add(EventApplication(event_id=ctf_event.id, student_id=aarav_stu.id, statement="Excited to lead Web Exploitation.", status="Shortlisted"))
    db.add(EventApplication(event_id=hack_event.id, student_id=diya_stu.id, statement="Bringing full-stack AI prototype experience.", status="Selected"))
    db.add(EventInvitation(event_id=ctf_event.id, student_id=aarav_stu.id, invited_by_user_id=faculty_user.id, role_label="Web Exploitation Lead", message="Invited based on your verified CTF record.", status="Pending"))

    sample_team = Team(event_id=hack_event.id, name="Hackathon Vanguard", status="Finalized", suitability_score=87.4, notes="Balanced full-stack & AI squad.", created_by_user_id=faculty_user.id)
    db.add(sample_team)
    db.flush()
    db.add(TeamMember(team_id=sample_team.id, student_id=diya_stu.id, assigned_role="Frontend", is_leader=True))
    db.add(TeamMember(team_id=sample_team.id, student_id=created_students[2][1].id, assigned_role="AI/ML", is_leader=False))
    db.add(TeamMember(team_id=sample_team.id, student_id=created_students[3][1].id, assigned_role="UI/UX", is_leader=False))

    db.add(EventAllocation(event_id=hack_event.id, student_id=diya_stu.id, team_id=sample_team.id, allocated_by_user_id=faculty_user.id, role_label="Frontend Lead", status="Confirmed", remarks="Top ranked candidate for Hackathon."))
    db.add(Evaluation(event_id=hack_event.id, student_id=diya_stu.id, evaluator_user_id=faculty_user.id, score=94.0, outcome="Best Prototype", feedback="Strong technical leadership and execution."))

    # Notifications
    db.add(Notification(user_id=aarav_user.id, title="Event Invitation Received", message="You are invited to National CyberShield CTF 2026 as Web Exploitation Lead.", category="invitation", action_url="/student/invitations"))
    db.add(Notification(user_id=aarav_user.id, title="AI Analysis Completed", message="AI check completed for AI Guardrails Mini-Challenge. Pending faculty verification.", category="ai", action_url="/student/verification"))
    db.add(Notification(user_id=faculty_user.id, title="2 Pending Activity Verifications", message="New student activity submissions are awaiting your review.", category="verification", action_url="/faculty/verification"))
    db.add(Notification(user_id=admin_user.id, title="Demo Environment Ready", message="STI platform initialized with clearly labeled demo records across 3 roles (Student, Faculty, Admin).", category="system", action_url="/admin/dashboard"))

    db.add(AuditLog(actor_user_id=admin_user.id, actor_email=admin_user.email, actor_role="ADMIN", action="SYSTEM_SEED", entity_type="database", details={"demo_data": True, "roles": ["STUDENT", "FACULTY", "ADMIN"]}))

    sync_authorized_students(db)
    db.commit()


def sync_authorized_students(db: Session) -> dict:
    """Provision the 20 authorized roster students (temp password = student ID) and deactivate all other student accounts."""
    role = db.query(Role).filter(Role.name == "STUDENT").first()
    if not role:
        role = Role(name="STUDENT", description="Student portal user")
        db.add(role)
        db.flush()

    dept = db.query(Department).filter(Department.code == "IT").first()
    if not dept:
        dept = db.query(Department).first()

    # Deactivate any student account NOT on the authorized roster
    deactivated = 0
    existing_students = db.query(User).filter(User.primary_role == "STUDENT").all()
    for u in existing_students:
        reg_no = u.student_profile.register_number if u.student_profile else None
        if not is_authorized_student_user(u.email, reg_no):
            if u.is_active:
                u.is_active = False
                deactivated += 1

    created = 0
    reactivated = 0
    for entry in AUTHORIZED_STUDENTS:
        email = entry["email"].lower()
        id_no = entry["id_no"].upper()
        full_name = entry["full_name"]

        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                full_name=full_name,
                password_hash=hash_password(id_no),
                primary_role="STUDENT",
                is_active=True,
                is_email_verified=True,
                is_demo=False,
            )
            db.add(user)
            db.flush()
            db.add(UserRole(user_id=user.id, role_id=role.id))
            student = Student(
                user_id=user.id,
                register_number=id_no,
                department_id=dept.id if dept else None,
                course="B.Tech",
                academic_year=1,
                section="A",
                is_available=True,
            )
            db.add(student)
            created += 1
        else:
            user.full_name = full_name
            user.is_demo = False
            if not user.is_active:
                user.is_active = True
                reactivated += 1
            if not user.student_profile:
                db.add(
                    Student(
                        user_id=user.id,
                        register_number=id_no,
                        department_id=dept.id if dept else None,
                        course="B.Tech",
                        academic_year=1,
                        section="A",
                        is_available=True,
                    )
                )
            elif user.student_profile.register_number != id_no:
                user.student_profile.register_number = id_no

    db.flush()
    return {"created": created, "reactivated": reactivated, "deactivated": deactivated}
