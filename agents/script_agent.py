"""
Script Generator Agent Module
Agent 4: Generates personalized calling scripts for HR outreach.
"""

import os
import json
import httpx
from typing import Dict, Any, Optional

from agents.base_agent import BaseAgent, AgentResponse


# Common Indian names for gender detection
FEMALE_NAMES = {
    'priya', 'neha', 'pooja', 'anjali', 'divya', 'sneha', 'kavita', 'sunita', 
    'meena', 'rekha', 'suman', 'geeta', 'anita', 'shweta', 'swati', 'preeti',
    'nisha', 'ritu', 'komal', 'manisha', 'sonia', 'rani', 'seema', 'usha',
    'lakshmi', 'padma', 'radha', 'sita', 'gita', 'maya', 'lata', 'asha',
    'harinder', 'harpreet', 'manpreet', 'gurpreet', 'amanpreet', 'navpreet',
    'kaur', 'simran', 'jaspreet', 'kiranpreet', 'rajveer', 'tanveer',
    'sakshi', 'khushi', 'aishwarya', 'shruti', 'aditi', 'deepika', 'kritika',
    'nikita', 'megha', 'richa', 'isha', 'tanya', 'shreya', 'kriti', 'pallavi',
    'rashmi', 'jyoti', 'archana', 'vandana', 'sapna', 'reena', 'babita',
    'kavya', 'srishti', 'ananya', 'diya', 'avni', 'anika', 'ishita', 'tanisha',
    'riya', 'sia', 'aanya', 'saanvi', 'pari', 'myra', 'kiara', 'anvi', 'aadya',
    'anukriti', 'aarti', 'bhavna', 'chitra', 'damini', 'ekta', 'fatima',
    'garima', 'hema', 'indira', 'janvi', 'kiran', 'lalita', 'madhu', 'namrata',
    'om', 'poonam', 'queen', 'rashi', 'sarita', 'taruna', 'uma', 'varsha',
    'yamini', 'zara', 'aarohi', 'bhumi', 'chhavi', 'devika', 'esha', 'falguni'
}

MALE_NAMES = {
    'rahul', 'amit', 'vijay', 'raj', 'sunil', 'anil', 'rajesh', 'suresh',
    'mukesh', 'rakesh', 'dinesh', 'mahesh', 'ramesh', 'naresh', 'yogesh',
    'ashish', 'manish', 'nitish', 'satish', 'girish', 'harish', 'paresh',
    'rajiv', 'sanjay', 'ajay', 'vijay', 'vinay', 'akshay', 'abhay', 'uday',
    'singh', 'kumar', 'sharma', 'verma', 'gupta', 'jain', 'agarwal',
    'arjun', 'karan', 'varun', 'tarun', 'arun', 'karun', 'nikhil', 'akhil',
    'sahil', 'rahil', 'rohan', 'mohan', 'sohan', 'kishan', 'ishan', 'rehan',
    'vivek', 'deepak', 'alok', 'ashok', 'vinod', 'pramod', 'manoj', 'saroj',
    'ravi', 'kavi', 'saurav', 'gaurav', 'vaibhav', 'prabhav', 'raghav',
    'harsh', 'yash', 'ayush', 'piyush', 'ankush', 'mayank', 'prashant',
    'nishant', 'hemant', 'sumant', 'vikrant', 'prateek', 'kartik', 'ritik',
    'rohit', 'mohit', 'sumit', 'amit', 'lalit', 'puneet', 'naveen', 'praveen',
    'harinder', 'harvinder', 'davinder', 'surinder', 'jatinder', 'narinder',
    'gurpreet', 'harpreet', 'manpreet', 'jaspreet', 'amarjeet', 'kuldeep',
    'sandeep', 'pradeep', 'rajdeep', 'mandeep', 'gurdeep', 'hardeep'
}


class ScriptGeneratorAgent(BaseAgent):
    """
    Agent 4: Script Generator Agent
    
    Responsibilities:
    - Fetches college information from database
    - Generates personalized calling scripts based on HR/company info
    - Incorporates college selling points and statistics
    - Properly formats names and detects gender for salutations
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None, 
        model: str = "gpt-4o",
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None
    ):
        """
        Initialize the Script Generator Agent.
        
        Args:
            api_key: OpenAI API key
            model: OpenAI model to use
            supabase_url: Supabase project URL
            supabase_key: Supabase API key
        """
        super().__init__(api_key=api_key, model=model, temperature=0.7, max_tokens=3000)
        self._name = "Script Generator Agent"
        self._description = "Generates personalized calling scripts for HR outreach"
        
        # Supabase configuration
        self.supabase_url = supabase_url or os.getenv('SUPABASE_URL')
        self.supabase_key = supabase_key or os.getenv('SUPABASE_KEY')
    
    @property
    def name(self) -> str:
        return self._name
    
    @property
    def description(self) -> str:
        return self._description
    
    @property
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        return """You are an expert placement coordinator assistant for engineering colleges.
Your task is to generate personalized, professional calling scripts for reaching out to HR contacts.
You create engaging pitches that highlight relevant college strengths based on the company's industry.
Your scripts are warm, professional, and persuasive without being pushy.
Focus on matching college strengths with company needs."""
    
    def _format_name(self, name: str) -> str:
        """Format name with proper title case."""
        if not name:
            return ""
        # Handle names like "harinder kaur" -> "Harinder Kaur"
        return ' '.join(word.capitalize() for word in name.strip().split())
    
    def _format_company_name(self, name: str) -> str:
        """Format company name with proper capitalization."""
        if not name:
            return ""
        # Handle company names - capitalize each word, but keep common abbreviations uppercase
        words = name.strip().split()
        formatted = []
        abbreviations = {'llp', 'pvt', 'ltd', 'inc', 'llc', 'it', 'ai', 'ml', 'hr', 'usa', 'uk'}
        for word in words:
            lower = word.lower()
            if lower in abbreviations:
                formatted.append(word.upper())
            elif word.isupper() and len(word) <= 4:
                formatted.append(word)  # Keep short uppercase words as-is (likely abbreviations)
            else:
                formatted.append(word.capitalize())
        return ' '.join(formatted)
    
    def _detect_gender(self, name: str) -> str:
        """
        Detect gender from name for proper salutation.
        Returns: 'male', 'female', or 'unknown'
        """
        if not name:
            return 'unknown'
        
        # Get first name and check
        first_name = name.strip().split()[0].lower()
        
        # Check against known names
        if first_name in FEMALE_NAMES:
            return 'female'
        if first_name in MALE_NAMES:
            return 'male'
        
        # Check last name for clues (like 'kaur' = female, 'singh' = could be either but often male)
        last_name = name.strip().split()[-1].lower() if len(name.split()) > 1 else ''
        if last_name == 'kaur':
            return 'female'
        if last_name == 'kumari':
            return 'female'
        
        # Common name endings
        if first_name.endswith(('a', 'i', 'ee', 'preet', 'leen', 'deep')) and first_name not in MALE_NAMES:
            return 'female'
        if first_name.endswith(('esh', 'aj', 'an', 'it', 'av', 'ik', 'al')) and first_name not in FEMALE_NAMES:
            return 'male'
        
        return 'unknown'
    
    def _get_salutation(self, name: str, gender: str) -> str:
        """Get appropriate salutation based on gender."""
        if gender == 'female':
            return 'Ms.'
        elif gender == 'male':
            return 'Mr.'
        else:
            return 'Mr./Ms.'
    
    def _get_pronoun(self, gender: str) -> dict:
        """Get pronouns based on gender."""
        if gender == 'female':
            return {'subject': 'she', 'object': 'her', 'possessive': 'her', 'honorific': 'Ma\'am'}
        elif gender == 'male':
            return {'subject': 'he', 'object': 'him', 'possessive': 'his', 'honorific': 'Sir'}
        else:
            return {'subject': 'they', 'object': 'them', 'possessive': 'their', 'honorific': 'Sir/Ma\'am'}
    
    def get_college_info(self, college_short_name: str = "CCET") -> Optional[Dict[str, Any]]:
        """
        Fetch college information from database.
        
        Args:
            college_short_name: Short name of the college (default: CCET)
            
        Returns:
            College information dict or None
        """
        if not self.supabase_url or not self.supabase_key:
            return None
        
        try:
            url = f"{self.supabase_url}/rest/v1/colleges"
            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": "application/json"
            }
            params = {
                "short_name": f"eq.{college_short_name}",
                "select": "*"
            }
            
            with httpx.Client(timeout=30.0) as client:
                response = client.get(url, headers=headers, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    if data:
                        return data[0]
            
            return None
        except Exception as e:
            print(f"Error fetching college info: {e}")
            return None
    
    def execute(
        self, 
        hr_contact: Dict[str, Any],
        college_short_name: str = "CCET"
    ) -> AgentResponse:
        """
        Generate a personalized calling script.
        
        Args:
            hr_contact: HR contact information from database
            college_short_name: Short name of the college
            
        Returns:
            AgentResponse with generated script
        """
        try:
            # Fetch college information
            college_info = self.get_college_info(college_short_name)
            
            if not college_info:
                # Use default CCET info if database fetch fails
                college_info = {
                    'college_name': 'Chandigarh College of Engineering and Technology',
                    'short_name': 'CCET',
                    'affiliation': 'Panjab University',
                    'average_package': 6.12,
                    'highest_package': 10.00,
                    'expected_package': 4.00,
                    'minimum_stipend': 10,
                    'placement_percentage': 85.00,
                    'available_branches': ['CSE', 'ECE', 'Mechanical', 'Civil'],
                    'notable_recruiters': ['Utrade', 'Edifecs', 'Gemini', 'GreyB', 'Melior', 'Spannovation', 'Honda', 'IOAGPL'],
                    'selling_points': {
                        'student_development': ['Pre-placement training programs', 'Mock interview sessions'],
                        'learning_resources': ['NPTEL course access', 'MIT OpenCourseWare access'],
                        'industry_connect': ['Alumni week programs', 'Industry expert lectures']
                    }
                }
            
            # Generate personalized script using AI
            script_data = self._generate_script(hr_contact, college_info)
            
            return AgentResponse(
                success=True,
                data=script_data,
                agent_name=self.name
            )
            
        except Exception as e:
            return AgentResponse(
                success=False,
                error=f"Script generation error: {str(e)}",
                agent_name=self.name
            )
    
    def _generate_script(
        self, 
        hr_contact: Dict[str, Any], 
        college_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate the personalized calling script using AI."""
        
        # Extract and format relevant info
        raw_company_name = hr_contact.get('company_name', 'your company')
        raw_hr_name = hr_contact.get('hr_name', '')
        raw_location = hr_contact.get('location', '')
        
        # Format names properly
        company_name = self._format_company_name(raw_company_name)
        hr_name = self._format_name(raw_hr_name)
        location = self._format_name(raw_location)
        
        # Detect gender and get appropriate salutation
        gender = self._detect_gender(raw_hr_name)
        salutation = self._get_salutation(hr_name, gender)
        pronouns = self._get_pronoun(gender)
        honorific = pronouns['honorific']
        
        # Get first name for personalization
        first_name = hr_name.split()[0] if hr_name else ""
        
        college_name = college_info.get('college_name', 'CCET')
        affiliation = college_info.get('affiliation', 'Panjab University')
        avg_package = college_info.get('average_package', 6.12)
        highest_package = college_info.get('highest_package', 10.00)
        expected_package = college_info.get('expected_package', 4.00)
        min_stipend = college_info.get('minimum_stipend', 10)
        placement_percentage = college_info.get('placement_percentage', 85.00)
        branches = college_info.get('available_branches', [])
        recruiters = college_info.get('notable_recruiters', [])
        selling_points = college_info.get('selling_points', {})
        
        # Build context for AI to generate talking points
        prompt = f"""Generate talking points for a placement call to an HR contact.

COMPANY: {company_name}
HR NAME: {hr_name} ({salutation})
LOCATION: {location if location else 'Not specified'}

COLLEGE: {college_name} (CCET)
- Affiliation: {affiliation}
- Average Package: ₹{avg_package} LPA
- Highest Package: ₹{highest_package} LPA
- Available Branches: {', '.join(branches) if isinstance(branches, list) else branches}
- Notable Recruiters: {', '.join(recruiters[:8]) if isinstance(recruiters, list) else recruiters}

TASK:
Provide 3 specific, compelling talking points that would interest this company. Focus on what makes CCET students valuable for their industry.

Respond in JSON format:
{{
    "talking_points": ["Point 1", "Point 2", "Point 3"],
    "recommended_branches": ["Branch 1", "Branch 2"],
    "industry_focus": "Brief description of what industry this company likely belongs to"
}}"""

        try:
            if self.client:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=1000,
                    response_format={"type": "json_object"}
                )
                
                ai_response = json.loads(response.choices[0].message.content)
            else:
                # Fallback if AI not configured
                ai_response = {
                    "talking_points": [
                        "Our JEE Mains qualified students bring strong analytical and problem-solving skills",
                        "Comprehensive pre-placement training ensures industry-ready candidates from day one",
                        "Strong focus on practical internships gives students real-world project experience"
                    ],
                    "recommended_branches": branches[:2] if branches else ["CSE", "ECE"],
                    "industry_focus": "Technology/Engineering"
                }
        except Exception as e:
            print(f"AI generation error: {e}")
            ai_response = {
                "talking_points": [
                    "JEE Mains qualified students with strong technical foundation",
                    "Industry-focused curriculum with practical training",
                    "Proven placement track record with top companies"
                ],
                "recommended_branches": branches[:2] if branches else ["CSE", "ECE"],
                "industry_focus": "Engineering"
            }
        
        # Build the formatted script
        full_script = f"""Good evening {honorific},

Am I speaking to {salutation} {hr_name}?
(If not the same person, ask for their name and confirm if they are working at {company_name})

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Hello {honorific},

My name is [Your Name], and I am a Training and Placement Coordinator from {college_name}. {honorific}, this call is regarding the placement drives in our college.

Is this the right time to talk to you?

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 IF NO:
"No problem, {honorific}. When would be a convenient time for me to call you back?"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 IF YES:

Thank you, {honorific}. Let me briefly introduce our college.

{college_name} is a {affiliation}-affiliated government college under the Chandigarh Administration. Our admission is exclusively through JEE Mains, which ensures we have academically strong and motivated students.

Our students undergo comprehensive pre-placement training and have significant practical experience through mandatory internships.

We have initiated placement drives for this session and would like to invite {company_name} to conduct a campus recruitment drive. We believe our students would be an excellent fit for your organization.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 IF THEY SEEM HESITANT:

"I understand, {honorific}. However, I'm confident that making this connection would be mutually beneficial. We at {college_name} have some exceptional talent who could be valuable assets to {company_name}. 

If you could consider conducting just one placement drive, I assure you that you won't be disappointed with the quality of our candidates."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 IF INTERESTED:

"That's wonderful, {honorific}! Could you please share your email address? I will send you our college brochure along with all the relevant details about our students and placement process."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CLOSING:

Thank you so much for your time, {honorific}. We look forward to having {company_name} at our campus.

Have a great day!"""
        
        # Important data section
        important_data = {
            'average_package': f"₹{avg_package} LPA",
            'highest_package': f"₹{highest_package} LPA",
            'expected_package': f"₹{expected_package} LPA",
            'minimum_stipend': f"₹{min_stipend}k/month",
            'placement_percentage': f"{placement_percentage}%",
            'branches': branches if isinstance(branches, list) else [],
            'notable_recruiters': recruiters if isinstance(recruiters, list) else []
        }
        
        return {
            'script': full_script,
            'talking_points': ai_response.get('talking_points', []),
            'recommended_branches': ai_response.get('recommended_branches', []),
            'industry_focus': ai_response.get('industry_focus', ''),
            'college_info': {
                'name': college_name,
                'short_name': college_info.get('short_name', 'CCET'),
                'affiliation': affiliation
            },
            'company_info': {
                'name': company_name,
                'hr_name': hr_name,
                'location': location,
                'salutation': salutation,
                'gender': gender
            },
            'important_data': important_data
        }
