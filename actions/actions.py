from typing import Any, Text, Dict, List, Optional
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet
import json
import os
import re
from difflib import SequenceMatcher


class ActionFacultyInfo(Action):
    """Custom action to provide faculty information with fuzzy matching and comprehensive search."""

    def name(self) -> Text:
        return "action_faculty_info"

    def __init__(self):
        super().__init__()
        self.faculty_data = self._load_faculty_data()

    def _load_faculty_data(self) -> Dict:
        """Load faculty data from JSON file with error handling."""
        try:
            faculty_file_path = os.path.join("actions", "faculty_data.json")
            with open(faculty_file_path, "r", encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            print(f"ERROR: faculty_data.json not found at {faculty_file_path}")
            return {}
        except json.JSONDecodeError as e:
            print(f"ERROR: Invalid JSON in faculty_data.json: {e}")
            return {}

    def _normalize_name(self, name: str) -> str:
        """Normalize faculty name for better matching."""
        if not name:
            return ""
        name = name.lower().strip()
        name = re.sub(r'\s+', ' ', name)
        name = name.replace('dr.', '').replace('dr', '').replace('prof.', '').replace('prof', '')
        name = name.replace('mr.', '').replace('mr', '').replace('ms.', '').replace('ms', '')
        name = name.strip()
        return name

    def _similarity_score(self, str1: str, str2: str) -> float:
        """Calculate similarity score between two strings."""
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()

    def _find_faculty_fuzzy(self, query_name: str) -> tuple:
        """Find faculty using fuzzy matching with multiple strategies."""
        if not query_name or not self.faculty_data:
            return None, 0.0

        normalized_query = self._normalize_name(query_name)
        best_match = None
        best_score = 0.0

        for faculty_key in self.faculty_data.keys():
            normalized_faculty = self._normalize_name(faculty_key)
            
            # Strategy 1: Exact match after normalization
            if normalized_query == normalized_faculty:
                return faculty_key, 1.0
            
            # Strategy 2: Check if query is contained in faculty name
            if normalized_query in normalized_faculty or normalized_faculty in normalized_query:
                score = 0.95
                if score > best_score:
                    best_score = score
                    best_match = faculty_key
            
            # Strategy 3: Full string similarity
            full_similarity = self._similarity_score(normalized_query, normalized_faculty)
            if full_similarity > best_score:
                best_score = full_similarity
                best_match = faculty_key
            
            # Strategy 4: Token-based matching (last name, first name)
            query_tokens = normalized_query.split()
            faculty_tokens = normalized_faculty.split()
            
            if query_tokens and faculty_tokens:
                # Check last name match
                if query_tokens[-1] == faculty_tokens[-1]:
                    score = 0.85
                    if score > best_score:
                        best_score = score
                        best_match = faculty_key
                
                # Check if all query tokens are in faculty name
                if all(token in faculty_tokens for token in query_tokens):
                    score = 0.90
                    if score > best_score:
                        best_score = score
                        best_match = faculty_key

        return best_match, best_score

    def _extract_faculty_name_from_text(self, text: str) -> str:
        """Extract potential faculty name from user query."""
        text = text.lower()
        
        # Remove common question words and phrases
        remove_patterns = [
            r'\b(tell me about|who is|information about|details of|give me details|show me|'
            r'share details|what does|where is|email of|contact|office address|profile of|'
            r'i want to know about|can you provide information on)\b',
            r'\b(professor|prof|doctor|dr|mr|ms|faculty|teacher)\b',
        ]
        
        for pattern in remove_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        text = text.strip()
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    def _format_faculty_response(self, faculty_name: str, faculty_info: Dict) -> str:
        """Format faculty information into a user-friendly response."""
        response_parts = [f"Here is the information about {faculty_name}:"]
        
        specialisation = faculty_info.get("specialisation", "").strip()
        if specialisation:
            response_parts.append(f"\nSpecialization: {specialisation}")
        else:
            response_parts.append("\nSpecialization: Information not available")
        
        email = faculty_info.get("email", "").strip()
        if email:
            response_parts.append(f"\nEmail: {email}")
        
        office = faculty_info.get("office", "").strip()
        if office:
            response_parts.append(f"\nOffice: {office}")
        
        return "\n".join(response_parts)

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        """Execute the action to provide faculty information."""
        
        if not self.faculty_data:
            dispatcher.utter_message(text="I apologize, but I'm currently unable to access faculty information. Please contact the admissions office at admission@vitap.ac.in or call 0863-2370444 for faculty details.")
            return []

        faculty_name_entity = next(tracker.get_latest_entity_values("faculty_name"), None)
        user_message = tracker.latest_message.get("text", "")
        
        query_name = faculty_name_entity if faculty_name_entity else self._extract_faculty_name_from_text(user_message)
        
        if not query_name:
            dispatcher.utter_message(text="I'd be happy to help with faculty information. Could you please specify which faculty member you'd like to know about? You can provide their name, and I'll find their details for you.")
            return []
        
        matched_faculty, confidence = self._find_faculty_fuzzy(query_name)
        
        if matched_faculty and confidence >= 0.65:
            faculty_info = self.faculty_data[matched_faculty]
            response = self._format_faculty_response(matched_faculty, faculty_info)
            dispatcher.utter_message(text=response)
            return [SlotSet("faculty_name", matched_faculty)]
        else:
            similar_matches = []
            for faculty_key in self.faculty_data.keys():
                score = self._similarity_score(self._normalize_name(query_name), self._normalize_name(faculty_key))
                if 0.4 <= score < 0.65:
                    similar_matches.append(faculty_key)
            
            if similar_matches:
                suggestions = ", ".join(similar_matches[:3])
                dispatcher.utter_message(text=f"I couldn't find an exact match for '{query_name}'. Did you mean one of these faculty members: {suggestions}? Please specify the correct name.")
            else:
                dispatcher.utter_message(text=f"I couldn't find information for '{query_name}'. Please check the spelling or provide the full name of the faculty member. You can also contact the department directly for faculty information.")
            
            return []

class ActionDeanInfo(Action):
    """
    Returns dean information for each school.
    Add this classname to domain.yml actions: - action_dean_info
    """

    def name(self) -> Text:
        return "action_dean_info"

    def normalize_school(self, school_raw: Optional[Text]) -> Optional[Text]:
        if not school_raw:
            return None
        s = school_raw.strip().lower()
        # normalize common variants
        if "scope" in s or "computer" in s:
            return "SCOPE"
        if "sense" in s or "electronics" in s:
            return "SENSE"
        if "smec" in s or "mechanical" in s:
            return "SMEC"
        if "sas" in s or "advanced sciences" in s or "science" in s:
            return "SAS"
        if "vish" in s or "social" in s or "humanities" in s:
            return "VISH"
        if "vsl" in s or "law" in s:
            return "VSL"
        if "vsb" in s or "business" in s:
            return "VSB"
        # fallback: check exact matches of canonical names
        canon = {
            "school of computer science and engineering": "SCOPE",
            "school of electronics engineering": "SENSE",
            "school of mechanical engineering": "SMEC",
            "school of advanced sciences": "SAS",
            "school of social sciences and humanities": "VISH",
            "school of law": "VSL",
            "vit-ap school of business": "VSB",
            "school of business": "VSB"
        }
        for k, v in canon.items():
            if k in s:
                return v
        return None

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        school_slot = tracker.get_slot("school_name")
        #entity_school = None
        if not school_slot:
            school_slot = next(tracker.get_latest_entity_values("school_name"), None)
        # Get extracted entity (if present)
        # Rasa will fill entity -> slot if domain configured, but check both
        #entities = tracker.latest_message.get("entities", [])
        #for e in entities:
            #if e.get("entity") == "school_name":
                #entity_school = e.get("value")
                #break

        # prefer slot if already set
        raw = school_slot or entity_school

        normalized = self.normalize_school(raw)

        if not normalized:
            # no school found â€” ask user to clarify (utter_ask_school_name should be in domain responses)
            dispatcher.utter_message(response="utter_ask_school_name")
            return []

        # canonical mapping (replace values below with real dean details)
        dean_db = {
            "SCOPE": {
                "name": "Dr. Sudhakar Ilango",
                "email": "dean.scope@vitap.ac.in, sudhakar.ilango@vitap.ac.in",
                "office": "CB; Room 320-C",
                "phone": "5459",
                "notes": "Dean, School of Computer Science and Engineering (SCOPE)"
            },
            "SENSE": {
                "name": "Dr. Umakanta Nanda",
                "email": "dean.sense@vitap.ac.in, umakanta.n@vitap.ac.in",
                "office": "AB1; Room 422-G",
                "phone": "5362",
                "notes": "Dean, School of Electronics Engineering (SENSE)"
            },
            "SMEC": {
                "name": "Dr. Dilipkumar Mohanty",
                "email": "dean.semc@vitap.ac.in, mohanty.dk@vitap.ac.in",
                "office": "AB1; Room 147",
                "phone": "5147",
                "notes": "Dean, School of Mechanical Engineering (SMEC)"
            },
            "SAS": {
                "name": "Dr. Srinivas S",
                "email": "dean.sas@vitap.ac.in, srinivas.s@vitap.ac.in",
                "office": "AB2; Room G23-A",
                "phone": "5331",
                "notes": "Dean, School of Advanced Sciences (SAS)"
            },
            "VISH": {
                "name": "Dr. Priyanka Ghosh",
                "email": "dean.vish@vitap.ac.in",
                "office": "AB2; Room 224",
                "phone": "5133",
                "notes": "Dean, School of Social Sciences & Humanities (VISH)"
            },
            "VSL": {
                "name": "Dr. Benarji Chakka",
                "email": "dean.vsl@vitap.ac.in, benarji.chakka@vitap.ac.in",
                "office": "AB2; Room 416",
                "phone": "",
                "notes": "Dean, School of Law (VSL)"
            },
            "VSB": {
                "name": "Dr. Arunkumar Sivakumar",
                "email": "dean.vsb@vitap.ac.in, arunkumar.sivakumar@vitap.ac.in",
                "office": "AB1; Room 410",
                "phone": "5847",
                "notes": "Dean, VIT-AP School of Business (VSB)"
            }
        }

        info = dean_db.get(normalized)

        if not info:
            dispatcher.utter_message(text=f"Sorry - I couldn't find dean details for {raw}.")
            return []

        # Build single formatted message
        msg_lines = [
            f"Dean information for {normalized}:",
            f"Name: {info.get('name')}",
            f"Email: {info.get('email')}",
            f"Office: {info.get('office')}",
            f"Phone: {info.get('phone')}",
            info.get('notes', "")
        ]
        message = "\n".join([line for line in msg_lines if line])

        # send exactly one message (prevents duplication)
        dispatcher.utter_message(text=message)

        # set slot so repeated queries in same session do not re-run unnecessarily
        return [SlotSet("school_name", normalized)]
        
class ActionProvideSchoolDetails(Action):
    """Custom action to provide detailed information about specific schools."""

    def name(self) -> Text:
        return "action_provide_school_details"

    def __init__(self):
        super().__init__()
        self.school_data = self._load_school_data()

    def _load_school_data(self) -> Dict:
        """Load comprehensive school information."""
        return {
            "scope": {
                "full_name": "School of Computer Science and Engineering (SCOPE)",
                "description": "SCOPE offers cutting-edge computer science education with focus on emerging technologies and industry-relevant skills.",
                "programs": [
                    "B.Tech in Computer Science and Engineering",
                    "B.Tech CSE with specializations in AI & ML, Data Analytics, Cyber Security, Edge Computing, Software Engineering, Geo Informatics, and Blockchain"
                ],
                "highlights": [
                    "State-of-the-art computing labs",
                    "Industry partnerships with leading tech companies",
                    "Strong focus on practical learning and projects",
                    "Research opportunities in AI, ML, IoT, and Cyber Security",
                    "Excellent placement record with top tech companies"
                ],
                "career_prospects": "Graduates work as Software Engineers, Data Scientists, AI/ML Engineers, Cybersecurity Analysts, Full Stack Developers in top IT companies and startups."
            },
            "sense": {
                "full_name": "School of Electronics Engineering (SENSE)",
                "description": "SENSE provides comprehensive education in electronics and communication engineering with emphasis on VLSI, embedded systems, and IoT.",
                "programs": [
                    "B.Tech in Electronics and Communication Engineering",
                    "Specializations in VLSI Design and Embedded Systems"
                ],
                "highlights": [
                    "Advanced electronics and communication labs",
                    "Focus on chip design and embedded systems",
                    "Industry collaborations for internships",
                    "Research in signal processing and wireless communications",
                    "Strong placement in semiconductor and electronics industries"
                ],
                "career_prospects": "Graduates work in semiconductor companies, telecom sector, embedded systems design, IoT development, and research organizations."
            },
            "smec": {
                "full_name": "School of Mechanical Engineering (SMEC)",
                "description": "SMEC offers comprehensive mechanical engineering education with specializations in automotive, energy, and manufacturing.",
                "programs": [
                    "B.Tech in Mechanical Engineering",
                    "Specializations in Automotive Engineering, Energy Engineering, and Smart Manufacturing"
                ],
                "highlights": [
                    "Advanced manufacturing and design labs",
                    "CAD/CAM and simulation facilities",
                    "Industry projects with automotive companies",
                    "Research in renewable energy and robotics",
                    "Strong industry connections for placements"
                ],
                "career_prospects": "Graduates work in automotive, aerospace, manufacturing, energy sectors as Design Engineers, Production Engineers, Quality Engineers, and R&D specialists."
            },
            "vsb": {
                "full_name": "VIT-AP School of Business (VSB)",
                "description": "VSB provides world-class business education with focus on analytics, fintech, and digital marketing.",
                "programs": [
                    "BBA (Honours) with specializations in Business Analytics, Digital Marketing, FinTech, General Management",
                    "B.Com (Finance Honours)"
                ],
                "highlights": [
                    "Industry-relevant curriculum",
                    "Corporate internships and live projects",
                    "Guest lectures by industry experts",
                    "Entrepreneurship development programs",
                    "Strong placement in consulting, banking, and corporate sectors"
                ],
                "career_prospects": "Graduates work in management consulting, banking, finance, marketing, business analytics, and entrepreneurship."
            },
            "vsl": {
                "full_name": "School of Law (VSL)",
                "description": "VSL offers integrated law programs combining legal education with liberal arts and business.",
                "programs": [
                    "BA LLB (Honours)",
                    "BBA LLB (Honours)"
                ],
                "highlights": [
                    "Comprehensive legal education",
                    "Moot court facilities",
                    "Legal aid clinics",
                    "Industry internships with law firms",
                    "Focus on corporate and constitutional law"
                ],
                "career_prospects": "Graduates work as lawyers, legal consultants, corporate counsels, judges, and legal advisors in various sectors."
            },
            "vish": {
                "full_name": "School of Social Sciences and Humanities (VISH)",
                "description": "VISH provides interdisciplinary education in humanities, social sciences, and liberal arts.",
                "programs": [
                    "Programs in Psychology, English, Media Studies",
                    "Interdisciplinary research opportunities"
                ],
                "highlights": [
                    "Focus on critical thinking and communication",
                    "Research in social sciences",
                    "Industry collaborations in media and content",
                    "Skill development programs",
                    "Career opportunities in diverse sectors"
                ],
                "career_prospects": "Graduates work in media, content writing, counseling, social research, NGOs, and education sectors."
            },
            "sas": {
                "full_name": "School of Advanced Sciences (SAS)",
                "description": "SAS offers programs in fundamental sciences including Mathematics, Physics, and Chemistry.",
                "programs": [
                    "M.Sc in Applied Mathematics",
                    "M.Sc in Physics",
                    "M.Sc in Chemistry",
                    "Ph.D programs in sciences"
                ],
                "highlights": [
                    "Advanced research facilities",
                    "Focus on computational sciences",
                    "Industry and academic research collaborations",
                    "Interdisciplinary research opportunities",
                    "Strong foundation for higher studies and research"
                ],
                "career_prospects": "Graduates pursue research, teaching, work in R&D departments, data science, and pursue doctoral studies."
            }
        }

    def _normalize_school_name(self, name: str) -> str:
        """Normalize school name for matching."""
        name = name.lower().strip()
        name = re.sub(r'\s+', ' ', name)
        return name

    def _find_school(self, query: str) -> str:
        """Find school based on query with flexible matching."""
        normalized_query = self._normalize_school_name(query)
        
        school_mappings = {
            "scope": ["scope", "computer science", "cse", "cs", "computer"],
            "sense": ["sense", "electronics", "ece", "electronics and communication"],
            "smec": ["smec", "mechanical", "me", "mechanical engineering"],
            "vsb": ["vsb", "business", "management", "bba", "commerce"],
            "vsl": ["vsl", "law", "legal"],
            "vish": ["vish", "humanities", "social sciences", "arts"],
            "sas": ["sas", "sciences", "advanced sciences", "physics", "chemistry", "mathematics"]
        }
        
        for school_key, keywords in school_mappings.items():
            if any(keyword in normalized_query for keyword in keywords):
                return school_key
        
        return None

    def _format_school_response(self, school_key: str, school_info: Dict) -> str:
        """Format school information into detailed response."""
        response_parts = [
            f"{school_info['full_name']}",
            f"\n{school_info['description']}\n"
        ]
        
        response_parts.append("Programs Offered:")
        for program in school_info['programs']:
            response_parts.append(f"- {program}")
        
        response_parts.append("\nKey Highlights:")
        for highlight in school_info['highlights']:
            response_parts.append(f"- {highlight}")
        
        response_parts.append(f"\nCareer Prospects: {school_info['career_prospects']}")
        
        return "\n".join(response_parts)

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        """Execute action to provide school details."""
        
        school_entity = next(tracker.get_latest_entity_values("school_name"), None)
        user_message = tracker.latest_message.get("text", "")
        
        query = school_entity if school_entity else user_message
        
        if not query:
            dispatcher.utter_message(text="Which school would you like to know about? VIT-AP has SCOPE (Computer Science), SENSE (Electronics), SMEC (Mechanical), VSB (Business), VSL (Law), VISH (Humanities), and SAS (Sciences).")
            return []
        
        school_key = self._find_school(query)
        
        if school_key and school_key in self.school_data:
            school_info = self.school_data[school_key]
            response = self._format_school_response(school_key, school_info)
            dispatcher.utter_message(text=response)
            return [SlotSet("school_name", school_key)]
        else:
            dispatcher.utter_message(text="I couldn't identify which school you're asking about. VIT-AP has the following schools: SCOPE (Computer Science), SENSE (Electronics), SMEC (Mechanical), VSB (Business), VSL (Law), VISH (Humanities), and SAS (Sciences). Which one would you like to know about?")
            return []


class ActionProvideProgramDetails(Action):
    """Custom action to provide detailed program information."""

    def name(self) -> Text:
        return "action_provide_program_details"

    def __init__(self):
        super().__init__()
        self.program_data = self._load_program_data()

    def _load_program_data(self) -> Dict:
        """Load comprehensive program information."""
        return {
            "btech_cse": {
                "full_name": "B.Tech in Computer Science and Engineering",
                "duration": "4 years (8 semesters)",
                "eligibility": "60% in Physics, Chemistry, Mathematics (PCM) in 12th standard; VITEEE entrance exam required",
                "specializations": [
                    "Artificial Intelligence and Machine Learning",
                    "Data Analytics",
                    "Cyber Security",
                    "Edge Computing",
                    "Software Engineering",
                    "Geo Informatics",
                    "Blockchain"
                ],
                "curriculum": "The program covers programming, data structures, algorithms, databases, computer networks, operating systems, software engineering, and specialized tracks based on chosen specialization.",
                "fee": "INR 1,95,000 per year (Category 1)",
                "career": "Software Developer, Data Scientist, AI/ML Engineer, Cybersecurity Analyst, Full Stack Developer",
                "top_recruiters": "Microsoft, Amazon, Google, TCS, Infosys, Wipro, Cognizant"
            },
            "btech_ece": {
                "full_name": "B.Tech in Electronics and Communication Engineering",
                "duration": "4 years (8 semesters)",
                "eligibility": "60% in Physics, Chemistry, Mathematics (PCM) in 12th standard; VITEEE entrance exam required",
                "specializations": [
                    "VLSI Design",
                    "Embedded Systems"
                ],
                "curriculum": "Covers electronic circuits, digital electronics, signals and systems, microprocessors, VLSI design, embedded systems, wireless communications.",
                "fee": "INR 1,95,000 per year (Category 1)",
                "career": "VLSI Design Engineer, Embedded Systems Engineer, Electronics Engineer, Telecom Engineer",
                "top_recruiters": "Intel, Qualcomm, Texas Instruments, Samsung, MediaTek"
            },
            "btech_mech": {
                "full_name": "B.Tech in Mechanical Engineering",
                "duration": "4 years (8 semesters)",
                "eligibility": "60% in Physics, Chemistry, Mathematics (PCM) in 12th standard; VITEEE entrance exam required",
                "specializations": [
                    "Automotive Engineering",
                    "Energy Engineering",
                    "Smart Manufacturing"
                ],
                "curriculum": "Covers thermodynamics, fluid mechanics, manufacturing processes, machine design, CAD/CAM, robotics, automotive systems.",
                "fee": "INR 1,95,000 per year (Category 1)",
                "career": "Mechanical Engineer, Automotive Engineer, Design Engineer, Manufacturing Engineer, Energy Engineer",
                "top_recruiters": "Tata Motors, Mahindra, Ashok Leyland, L&T, Siemens"
            },
            "bba": {
                "full_name": "BBA (Honours)",
                "duration": "4 years (8 semesters)",
                "eligibility": "50% in 10+2 from recognized board",
                "specializations": [
                    "Business Analytics",
                    "Digital Marketing",
                    "FinTech",
                    "General Management"
                ],
                "curriculum": "Covers business fundamentals, marketing, finance, HR, operations, business analytics, digital marketing, entrepreneurship.",
                "fee": "INR 80,000 to INR 1,25,000 per year",
                "career": "Business Analyst, Marketing Manager, Financial Analyst, HR Manager, Management Consultant",
                "top_recruiters": "Deloitte, KPMG, EY, ICICI Bank, HDFC Bank"
            },
            "bcom": {
                "full_name": "B.Com (Finance Honours)",
                "duration": "3 years (6 semesters)",
                "eligibility": "50% in 10+2 from recognized board",
                "specializations": ["Finance"],
                "curriculum": "Covers accounting, taxation, financial management, auditing, corporate finance, investment analysis.",
                "fee": "INR 80,000 to INR 1,25,000 per year",
                "career": "Accountant, Financial Analyst, Tax Consultant, Auditor, Investment Banker",
                "top_recruiters": "Big 4 firms, Banks, Financial institutions"
            },
            "ba_llb": {
                "full_name": "BA LLB (Honours)",
                "duration": "5 years (10 semesters)",
                "eligibility": "50% in 10+2 from recognized board",
                "specializations": ["Integrated Law with Liberal Arts"],
                "curriculum": "Covers constitutional law, criminal law, contract law, corporate law, along with humanities subjects.",
                "fee": "Contact admissions office for fee details",
                "career": "Lawyer, Legal Consultant, Corporate Counsel, Judge, Legal Advisor",
                "top_recruiters": "Law firms, Corporate legal departments, Government"
            },
            "msc_data_science": {
                "full_name": "M.Sc in Data Science",
                "duration": "2 years (4 semesters)",
                "eligibility": "Bachelor's degree in relevant field with 60% marks",
                "specializations": ["Data Science and Analytics"],
                "curriculum": "Advanced statistics, machine learning, big data analytics, data visualization, AI applications.",
                "fee": "INR 80,000 to INR 98,000 per year",
                "career": "Data Scientist, ML Engineer, Data Analyst, Business Intelligence Analyst",
                "top_recruiters": "Tech companies, Consulting firms, Analytics companies"
            }
        }

    def _normalize_program_name(self, name: str) -> str:
        """Normalize program name for matching."""
        if not name:
            return ""
        name = name.lower().strip()
        name = re.sub(r'\s+', ' ', name)
        name = name.replace('b.tech', 'btech').replace('b tech', 'btech')
        name = name.replace('m.tech', 'mtech').replace('m tech', 'mtech')
        name = name.replace('m.sc', 'msc').replace('m sc', 'msc')
        return name

    def _find_program(self, query: str) -> str:
        """Find program based on query."""
        if not query:
            return None
        normalized_query = self._normalize_program_name(query)
        
        program_mappings = {
            "btech_cse": ["btech cse", "computer science", "btech cs", "cse", "computer science engineering"],
            "btech_ece": ["btech ece", "electronics", "electronics and communication", "ece"],
            "btech_mech": ["btech mechanical", "mechanical engineering", "btech mech", "mechanical"],
            "bba": ["bba", "business administration", "bachelor of business"],
            "bcom": ["bcom", "b.com", "commerce", "bachelor of commerce"],
            "ba_llb": ["ba llb", "law", "ba law", "ballb"],
            "msc_data_science": ["msc data science", "data science masters", "msc ds"]
        }
        
        for program_key, keywords in program_mappings.items():
            if any(keyword in normalized_query for keyword in keywords):
                return program_key
        
        return None

    def _format_program_response(self, program_key: str, program_info: Dict) -> str:
        """Format program information into detailed response."""
        response_parts = [
            f"{program_info['full_name']}",
            f"\nDuration: {program_info['duration']}",
            f"\nEligibility: {program_info['eligibility']}\n"
        ]
        
        if program_info.get('specializations'):
            response_parts.append("Specializations Available:")
            for spec in program_info['specializations']:
                response_parts.append(f"- {spec}")
            response_parts.append("")
        
        response_parts.append(f"Curriculum Overview: {program_info['curriculum']}\n")
        response_parts.append(f"Fee Structure: {program_info['fee']}\n")
        response_parts.append(f"Career Prospects: {program_info['career']}\n")
        response_parts.append(f"Top Recruiters: {program_info['top_recruiters']}")
        
        return "\n".join(response_parts)

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        """Execute action to provide program details."""
        
        program_entity = next(tracker.get_latest_entity_values("program_name"), None)
        user_message = tracker.latest_message.get("text", "")
        
        query = program_entity if program_entity else user_message
        
        if not query:
            dispatcher.utter_message(text="Which program would you like to know about? We offer B.Tech (CSE, ECE, Mechanical), BBA, B.Com, BA LLB, M.Sc Data Science, and more.")
            return []
        
        program_key = self._find_program(query)
        
        if program_key and program_key in self.program_data:
            program_info = self.program_data[program_key]
            response = self._format_program_response(program_key, program_info)
            dispatcher.utter_message(text=response)
            return [SlotSet("program_name", program_key)]
        else:
            dispatcher.utter_message(text="I couldn't identify which program you're asking about. Could you please specify? We offer B.Tech in CSE, ECE, Mechanical Engineering, BBA, B.Com, BA LLB, M.Sc Data Science, and several other programs.")
            return []


class ActionProvideContactDetails(Action):
    """Custom action to provide contact information based on query context."""

    def name(self) -> Text:
        return "action_provide_contact_details"

    def __init__(self):
        super().__init__()
        self.contact_data = self._load_contact_data()

    def _load_contact_data(self) -> Dict:
        """Load comprehensive contact information."""
        return {
            "general": {
                "email": "info@vitap.ac.in",
                "phone": "0863-2370444",
                "address": "VIT-AP University, Beside AP Secretariat, Amaravati, 522241, Andhra Pradesh, India"
            },
            "admissions": {
                "email": "admission@vitap.ac.in",
                "phone": "0863-2370444",
                "website": "https://vitap.ac.in/admissions"
            },
            "hyderabad_office": {
                "address": "Vasavi MPM Grand, Ameerpet, Hyderabad",
                "phone": "040-29559555"
            },
            "departments": {
                "scope": "SCOPE (Computer Science): CB Block",
                "sense": "SENSE (Electronics): AB-1 Block",
                "smec": "SMEC (Mechanical): AB-2 Block",
                "vsb": "VSB (Business): Academic Block"
            }
        }

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        """Execute action to provide contact details."""
        
        user_message = tracker.latest_message.get("text", "").lower()
        
        response_parts = ["Contact Information for VIT-AP University:\n"]
        
        if "admission" in user_message or "apply" in user_message:
            response_parts.append("Admissions Office:")
            response_parts.append(f"Email: {self.contact_data['admissions']['email']}")
            response_parts.append(f"Phone: {self.contact_data['admissions']['phone']}")
            response_parts.append(f"Website: {self.contact_data['admissions']['website']}\n")
        
        response_parts.append("General Enquiries:")
        response_parts.append(f"Email: {self.contact_data['general']['email']}")
        response_parts.append(f"Phone: {self.contact_data['general']['phone']}")
        response_parts.append(f"Address: {self.contact_data['general']['address']}\n")
        
        if "hyderabad" in user_message:
            response_parts.append("Hyderabad Office:")
            response_parts.append(f"Address: {self.contact_data['hyderabad_office']['address']}")
            response_parts.append(f"Phone: {self.contact_data['hyderabad_office']['phone']}")
        
        dispatcher.utter_message(text="\n".join(response_parts))
        return []


class ActionProvideFeeDetails(Action):
    """Custom action to provide detailed fee structure information."""

    def name(self) -> Text:
        return "action_provide_fee_details"

    def __init__(self):
        super().__init__()
        self.fee_data = self._load_fee_data()

    def _load_fee_data(self) -> Dict:
        """Load comprehensive fee structure data."""
        return {
            "btech": {
                "category_1": "INR 1,95,000 per year",
                "category_2": "INR 1,75,000 per year",
                "category_3": "INR 1,55,000 per year",
                "category_4": "INR 1,35,000 per year",
                "category_5": "INR 1,20,000 per year",
                "caution_deposit": "INR 3,000 (one-time, refundable)",
                "additional_info": "Fee varies based on VITEEE rank"
            },
            "integrated_mtech": {
                "range": "INR 1,20,000 to INR 2,95,000 per year based on category",
                "caution_deposit": "INR 3,000 (one-time, refundable)"
            },
            "msc_data_science": {
                "range": "INR 80,000 to INR 98,000 per year",
                "caution_deposit": "INR 3,000 (one-time, refundable)"
            },
            "bba": {
                "range": "INR 80,000 to INR 1,25,000 per year based on category"
            },
            "hostel": {
                "admission_fee": "INR 15,000 (one-time)",
                "caution_deposit": "INR 15,000 (refundable)",
                "additional_info": "Room charges vary based on occupancy (2/4/5/6/8/10/12 sharing)"
            }
        }

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        """Execute action to provide fee details."""
        
        user_message = tracker.latest_message.get("text", "").lower()
        program_entity = next(tracker.get_latest_entity_values("program_name"), None)
        
        response_parts = ["Fee Structure Information:\n"]
        
        if "btech" in user_message or "b.tech" in user_message or "engineering" in user_message:
            btech_fees = self.fee_data["btech"]
            response_parts.append("B.Tech Programs:")
            response_parts.append(f"Category 1: {btech_fees['category_1']}")
            response_parts.append(f"Category 2: {btech_fees['category_2']}")
            response_parts.append(f"Category 3: {btech_fees['category_3']}")
            response_parts.append(f"Category 4: {btech_fees['category_4']}")
            response_parts.append(f"Category 5: {btech_fees['category_5']}")
            response_parts.append(f"Caution Deposit: {btech_fees['caution_deposit']}")
            response_parts.append(f"Note: {btech_fees['additional_info']}\n")
        
        if "integrated" in user_message or "mtech" in user_message:
            mtech_fees = self.fee_data["integrated_mtech"]
            response_parts.append("Integrated M.Tech Programs:")
            response_parts.append(f"Fee Range: {mtech_fees['range']}")
            response_parts.append(f"Caution Deposit: {mtech_fees['caution_deposit']}\n")
        
        if "msc" in user_message or "data science" in user_message:
            msc_fees = self.fee_data["msc_data_science"]
            response_parts.append("M.Sc Data Science:")
            response_parts.append(f"Fee Range: {msc_fees['range']}")
            response_parts.append(f"Caution Deposit: {msc_fees['caution_deposit']}\n")
        
        if "bba" in user_message or "business" in user_message:
            bba_fees = self.fee_data["bba"]
            response_parts.append("BBA Programs:")
            response_parts.append(f"Fee Range: {bba_fees['range']}\n")
        
        if "hostel" in user_message or "accommodation" in user_message:
            hostel_fees = self.fee_data["hostel"]
            response_parts.append("Hostel Fees:")
            response_parts.append(f"Admission Fee: {hostel_fees['admission_fee']}")
            response_parts.append(f"Caution Deposit: {hostel_fees['caution_deposit']}")
            response_parts.append(f"Note: {hostel_fees['additional_info']}\n")
        
        if len(response_parts) == 1:
            response_parts.append("B.Tech Programs: INR 1,95,000 per year (Category 1) + INR 3,000 caution deposit")
            response_parts.append("BBA Programs: INR 80,000 to INR 1,25,000 per year")
            response_parts.append("M.Sc Data Science: INR 80,000 to INR 98,000 per year")
            response_parts.append("\nFor detailed fee structure: https://vitap.ac.in/fees-and-scholarships")
        
        dispatcher.utter_message(text="\n".join(response_parts))
        return []

class ActionOfficeInfo(Action):
    """Custom action to provide office information with fuzzy matching."""

    def name(self) -> Text:
        return "action_office_info"

    def __init__(self):
        super().__init__()
        self.office_data = self._load_office_data()

    def _load_office_data(self) -> Dict:
        """Load office data from JSON file with error handling."""
        try:
            office_file_path = os.path.join("actions", "office_data.json")
            with open(office_file_path, "r", encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            print(f"ERROR: office_data.json not found at {office_file_path}")
            return {}
        except json.JSONDecodeError as e:
            print(f"ERROR: Invalid JSON in office_data.json: {e}")
            return {}

    def _normalize_office_name(self, name: str) -> str:
        """Normalize office name for better matching."""
        if not name:
            return ""
        name = name.lower().strip()
        name = re.sub(r'\s+', ' ', name)
        # Remove common words
        name = name.replace('office', '').strip()
        return name

    def _similarity_score(self, str1: str, str2: str) -> float:
        """Calculate similarity score between two strings."""
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()

    def _find_office_fuzzy(self, query_name: str) -> tuple:
        """Find office using fuzzy matching with multiple strategies."""
        if not query_name or not self.office_data:
            return None, 0.0

        normalized_query = self._normalize_office_name(query_name)
        best_match = None
        best_score = 0.0

        for office_key in self.office_data.keys():
            office_info = self.office_data[office_key]
            normalized_office = self._normalize_office_name(office_key)
            
            # Strategy 1: Exact match after normalization
            if normalized_query == normalized_office:
                return office_key, 1.0
            
            # Strategy 2: Check abbreviation match
            if 'abbreviation' in office_info:
                abbr = office_info['abbreviation'].lower()
                if normalized_query == abbr or abbr in normalized_query:
                    return office_key, 0.98
            
            # Strategy 3: Check if query is contained in office name
            if normalized_query in normalized_office or normalized_office in normalized_query:
                score = 0.95
                if score > best_score:
                    best_score = score
                    best_match = office_key
            
            # Strategy 4: Full string similarity
            full_similarity = self._similarity_score(normalized_query, normalized_office)
            if full_similarity > best_score:
                best_score = full_similarity
                best_match = office_key
            
            # Strategy 5: Token-based matching
            query_tokens = normalized_query.split()
            office_tokens = normalized_office.split()
            
            if query_tokens and office_tokens:
                # Check if all query tokens are in office name
                if all(any(qt in ot for ot in office_tokens) for qt in query_tokens):
                    score = 0.90
                    if score > best_score:
                        best_score = score
                        best_match = office_key

        return best_match, best_score

    def _extract_office_name_from_text(self, text: str) -> str:
        """Extract potential office name from user query."""
        text = text.lower()
        
        # Remove common question words and phrases
        remove_patterns = [
            r'\b(tell me about|where is|information about|details of|give me details|'
            r'show me|share details|what is|how to contact|contact|office address|'
            r'location of|email of|phone number of|i want to know about)\b',
            r'\b(the|a|an)\b',
        ]
        
        for pattern in remove_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        text = text.strip()
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    def _format_office_response(self, office_name: str, office_info: Dict) -> str:
        """Format office information into a user-friendly response."""
        response_parts = [f"Here is the information about {office_name}:"]
        
        head = office_info.get("head", "").strip()
        if head:
            response_parts.append(f"\nHead: {head}")
        
        location = office_info.get("location", "").strip()
        if location:
            response_parts.append(f"\nLocation: {location}")
        
        email = office_info.get("email", "").strip()
        if email:
            response_parts.append(f"\nEmail: {email}")
        
        phone = office_info.get("phone", "").strip()
        if phone:
            response_parts.append(f"\nPhone: {phone}")
        
        extension = office_info.get("extension", "").strip()
        if extension:
            response_parts.append(f"\nExtension: {extension}")
        
        if 'abbreviation' in office_info:
            response_parts.append(f"\nAlso known as: {office_info['abbreviation']}")
        
        return "\n".join(response_parts)

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        """Execute the action to provide office information."""
        
        if not self.office_data:
            dispatcher.utter_message(text="I apologize, but I'm currently unable to access office information. Please contact the main office at info@vitap.ac.in or call 0863-2370444 for assistance.")
            return []

        office_name_entity = next(tracker.get_latest_entity_values("office_name"), None)
        user_message = tracker.latest_message.get("text", "")
        
        query_name = office_name_entity if office_name_entity else self._extract_office_name_from_text(user_message)
        
        if not query_name:
            dispatcher.utter_message(text="I'd be happy to help with office information. Could you please specify which office you'd like to know about? For example: Admissions Office, Student Welfare, CDC, CTS, Finance Office, etc.")
            return []
        
        matched_office, confidence = self._find_office_fuzzy(query_name)
        
        if matched_office and confidence >= 0.65:
            office_info = self.office_data[matched_office]
            response = self._format_office_response(matched_office, office_info)
            dispatcher.utter_message(text=response)
            return [SlotSet("office_name", matched_office)]
        else:
            similar_matches = []
            for office_key in self.office_data.keys():
                score = self._similarity_score(self._normalize_office_name(query_name), self._normalize_office_name(office_key))
                if 0.4 <= score < 0.65:
                    similar_matches.append(office_key)
            
            if similar_matches:
                suggestions = ", ".join(similar_matches[:3])
                dispatcher.utter_message(text=f"I couldn't find an exact match for '{query_name}'. Did you mean one of these offices: {suggestions}? Please specify the correct name.")
            else:
                dispatcher.utter_message(text=f"I couldn't find information for '{query_name}'. Please check the spelling or try searching for: Admissions, Academics, Student Welfare, CDC, Finance, HR, International Relations, etc.")
            
            return []
