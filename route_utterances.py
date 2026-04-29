"""
Route Utterances for Semantic Router
=====================================
Each key is an agent ID (matching agent_registry.json).
Each value is a list of example utterances — diverse phrasings
that real users would type when they need that application.

Guidelines used when writing these:
  - Mix formal / informal / misspelled / abbreviated phrasing
  - Include both questions and statements
  - Cover every sub-feature the agent handles
  - Avoid utterances that bleed into another agent's scope
"""

ROUTE_UTTERANCES = {

    # 1. CANVAS

    "canvas": [
    
        "How do I submit my assignment?",
        "Where do I upload my homework?",
        "I need to turn in my essay",
        "How to submit assignment on canvas",
        "Where can I find my assignment due dates?",
        "I forgot to submit my assignment, can I still turn it in?",
        "How do I resubmit an assignment?",
        "My assignment submission failed",
        "Where do I see upcoming assignments?",
        "I can't find the assignment upload button",

        "Where can I check my quiz grades?",
        "How do I see my grades?",
        "I want to check my grade for INFO 101",
        "What did I get on my midterm?",
        "I want to view my midterm grade",
        "Where do I view my midterm grade?",
        "How do I check my midterm score as a student?",
        "I need to see the grade for my midterm exam",
        "Where are my course grades?",
        "How do I view my grade breakdown?",
        "Can I see my graded assignments?",
        "My professor hasn't posted grades yet",
        "Where do I find my weighted grade?",
        "I want to see my overall grade in a class",

        "I want to view the syllabus for my course",
        "Where do I find the syllabus?",
        "How do I access course materials?",
        "I need to download the lecture slides",
        "Where are the lecture notes posted?",
        "How do I find readings for my class?",
        "I can't find the course files",
        "Where does my professor post slides?",

        "I have a quiz to take online",
        "Where do I take my online exam?",
        "How do I start a timed quiz?",
        "My quiz won't load on canvas",
        "I need to take a practice quiz",
        "Where do I find the exam on canvas?",

        # Discussions
        "How do I post on the discussion board?",
        "I need to reply to a discussion post",
        "Where are the class discussions?",
        "How do I participate in the class forum?",

        # Modules / Navigation
        "Where do I find the modules for my course?",
        "How do I navigate canvas?",
        "I can't find my course on canvas",
        "My course isn't showing up in canvas",
        "How do I access my class page?",

        # Announcements / Communication
        "Where do I see class announcements?",
        "My professor posted an announcement I can't find",
        "How do I message my professor on canvas?",
        "I want to send a message to my instructor",

        # General
        "How do I use canvas?",
        "I need help with canvas",
        "Canvas is not working for me",
        "I can't log into canvas",
        "What is canvas used for?",

        # Student checking if professor has posted grades
        "Did my professor post my midterm score yet?",
        "Has my instructor updated my grade?",
        "I want to see if my professor graded my exam",
        "Where do I check if my professor posted my quiz grade?",
        "My professor hasn't posted my assignment grade yet",
        "Did my teacher grade my paper?",
        "I want to check if my score was posted by my professor",

        # Typo-resistant variants
        "how do i submitt my assgnment",
        "where do i turn in my assignmnt",
        "I need to upload my homwework",
        "submitting assignmnt on canvas",
    ],

    # -------------------------------------------------------------------------
    # 2. EXCHANGE ONLINE (OUTLOOK)
    # -------------------------------------------------------------------------
    "exchange_online": [
        # Read / Check email
        "I need to check my IU email",
        "How do I access my university email?",
        "Where do I read my emails?",
        "Open my IU inbox",
        "I want to check my outlook",
        "How do I log into my IU email?",
        "Where is my IU mailbox?",
        "I need to read an email from my professor",
        "How do I access outlook web app?",

        # Send email
        "How do I send an email?",
        "I need to email my professor",
        "I want to send an email to my advisor",
        "How do I compose a new email?",
        "I need to reply to an email",
        "How do I forward an email?",
        "I want to send an attachment via email",

        # Calendar / Meetings
        "Where is my outlook calendar?",
        "How do I schedule a meeting in Outlook?",
        "I need to check my calendar",
        "How do I send a meeting invite?",
        "I want to create a calendar event",
        "Where do I see my upcoming meetings?",
        "How do I accept a meeting invitation?",
        "I need to set up a recurring meeting",

        # Contacts
        "Where do I find my email contacts?",
        "How do I add a contact in outlook?",
        "I need to look up someone's IU email address",

        # Email management
        "How do I organize my emails into folders?",
        "I want to set up an email filter",
        "My inbox is full, how do I free up space?",
        "How do I set an out-of-office reply?",
        "I need to set up email forwarding",
        "How do I search for an old email?",
        "I can't find an email someone sent me",

        # General
        "My IU email is not working",
        "I can't access my email",
        "IU webmail",
        "Where is OWA?",
        "Outlook web access",
        "How do I access my university mail?",
    ],

    # -------------------------------------------------------------------------
    # 3. KUALI TIME
    # -------------------------------------------------------------------------
    "kuali_time": [
        # Clock in/out
        "Where do I clock in for my student job?",
        "How do I clock in?",
        "I need to clock out",
        "I forgot to clock in this morning",
        "How do I punch in for work?",
        "Where do I log my start time?",

        # Timesheet / Hours
        "How do I fill out my timesheet?",
        "I need to submit my timecard",
        "Where do I log my work hours?",
        "How do I edit my timesheet?",
        "I made a mistake on my timesheet",
        "I need to correct my hours",
        "How do I add hours to my timesheet?",
        "Where do I enter my work hours for the week?",
        "I forgot to log my hours yesterday",
        "How do I submit my time for approval?",

        # Review / History
        "I want to check my past timesheets",
        "Where do I see my hours for last pay period?",
        "How do I view my time history?",
        "I need to review my previous time entries",

        # Supervisor / Approval
        "How do I approve my employee's timesheet?",
        "I need to approve time entries for my student workers",
        "Where do I review timesheets as a supervisor?",
        "How do I reject a timesheet entry?",

        # General
        "What is Kuali Time?",
        "I need help with my timesheet",
        "The timesheet system isn't working",
        "How do I access the timekeeping system?",
        "I can't log into Kuali Time",
    ],

    # -------------------------------------------------------------------------
    # 4. STUDENT CENTER (SIS)
    # -------------------------------------------------------------------------
    "student_center": [
        # Registration
        "How do I register for classes next semester?",
        "I want to enroll in a course",
        "Where do I sign up for classes?",
        "How do I add a class to my schedule?",
        "I need to register for fall classes",
        "When does registration open?",
        "How do I search for available classes?",
        "I want to find open sections for a course",
        "Registration is open — where do I add new courses?",
        "I need to add a class to my enrollment",
        "Where do I add courses to my schedule during registration?",
        "I want to add a class this semester",
        "How do I add a course to my semester schedule?",
        "I need to add a new course",
        "How do I add another class during enrollment?",

        # Drop / Swap
        "I want to drop a course",
        "How do I drop a class?",
        "I need to swap a class",
        "How do I switch from one section to another?",
        "I want to withdraw from a course",
        "Can I still drop a class after the deadline?",

        # Schedule
        "Where do I see my class schedule?",
        "I want to view my weekly schedule",
        "What classes am I enrolled in?",
        "How do I print my class schedule?",
        "I need to check my enrollment status",

        # Academic Records / Grades
        "Where do I see my official semester grades?",
        "I want to check my GPA",
        "What is my cumulative GPA?",
        "How do I view my academic standing?",

        # Holds
        "I have a registration hold on my account",
        "How do I remove a hold?",
        "What holds are on my student account?",
        "I can't register because of a hold",
        "Why is there a hold on my registration?",

        # Enrollment dates
        "When is my enrollment appointment?",
        "What is my registration date and time?",
        "How do I find my enrollment window?",

        # Financial aid status / eligibility (SIS summary view only — applying goes to financial_aid_assistance)
        "Where do I see my financial aid summary in student center?",
        "How do I check my financial aid eligibility?",
        "I want to see what financial aid I qualify for",
        "Where do I check if I'm eligible for aid?",
        "How do I check my financial aid status in SIS?",

        # General
        "How do I access student center?",
        "I can't log into SIS",
        "Where is student self-service?",
        "I need to access my student records",
    ],

    # -------------------------------------------------------------------------
    # 5. BUY.IU
    # -------------------------------------------------------------------------
    "buy_iu": [
        "How do I create a purchase requisition?",
        "I need to submit a purchase order",
        "Where do I buy office supplies for my department?",
        "How do I order equipment through the university?",
        "I need to find an approved vendor",
        "Where do I manage purchase orders?",
        "How do I check the status of my requisition?",
        "I need to order lab supplies",
        "Where is the university procurement system?",
        "How do I use BUY.IU?",
        "I need to create a new supplier request",
        "How do I manage contracts in the procurement system?",
        "Where do I submit a purchasing request?",
        "I need to buy something for my department",
        "How do I approve a purchase requisition?",
        "Where do I find the university supplier catalog?",
        "I need to check my pending purchase orders",
        "How do I order through the IU procurement portal?",
    ],

    # -------------------------------------------------------------------------
    # 6. STUDENT ENGAGEMENT ROSTER (SER)
    # -------------------------------------------------------------------------
    "ser_student_engagement": [
        "Where do I see my faculty feedback?",
        "How do I check my attendance observations?",
        "My professor left a comment about my engagement",
        "Where do I view academic alerts?",
        "I got a notification about my class performance",
        "How do I check my engagement report?",
        "Where do I see faculty recommendations?",
        "I want to view feedback from my instructor",
        "How do I check if my professor flagged my attendance?",
        "Where are my class engagement observations?",
        "I heard my professor submitted an academic alert for me",
        "How do I see early warnings about my performance?",
        "What is the student engagement roster?",
        "I want to check my academic engagement feedback",
        "Where do I find observations from my professor?",
    ],

    # -------------------------------------------------------------------------
    # 7. EMPLOYEE SELF-SERVICE CENTER
    # -------------------------------------------------------------------------
    "employee_center": [
        # Paycheck
        "I want to view my paycheck",
        "Where do I see my pay stub?",
        "How do I check my last paycheck?",
        "I need to see my pay details",
        "Where do I find my payroll information?",
        "How much did I get paid last pay period?",
        "I want to view my salary breakdown",

        # Benefits
        "How do I enroll in benefits?",
        "Where do I manage my health insurance?",
        "I need to update my benefits elections",
        "When is open enrollment for benefits?",
        "How do I add a dependent to my insurance?",
        "Where do I see my dental plan?",

        # Tax forms
        "Where do I update my tax withholdings?",
        "How do I change my W-4?",

        # Total rewards
        "Where do I view my total rewards statement?",
        "How do I see my total compensation?",

        # Personal info
        "How do I update my address as an employee?",
        "I need to change my direct deposit information",
        "Where do I update my emergency contact?",
        "How do I change my name in the HR system?",
        "I need to update my bank account for direct deposit",

        # General
        "How do I access employee self-service?",
        "Where is the employee center?",
        "I need help with my employee information",
        "I can't find my pay information",
    ],

    # -------------------------------------------------------------------------
    # 8. BURSAR BILL
    # -------------------------------------------------------------------------
    "bursar_bill": [
        # View bill
        "How do I pay my tuition bill?",
        "Where do I see my tuition balance?",
        "I want to check how much I owe",
        "What is my current account balance?",
        "Where do I view my bursar statement?",
        "How do I see my fee breakdown?",
        "I need to check my student account balance",
        "Where can I see my tuition charges?",

        # Make payment
        "I need to make a tuition payment",
        "How do I pay my university bill online?",
        "Where do I submit a payment?",
        "I want to pay my fees",
        "How do I make a payment on my student account?",
        "Can I pay my tuition with a credit card?",
        "I need to set up a payment plan",
        "How do I make a partial payment?",

        # Third party
        "My parents want to view my bill",
        "How does a third party pay my tuition?",
        "I want to give my sponsor access to my bill",
        "How do I authorize someone to view my account?",

        # General
        "Where is the bursar office online?",
        "I have a question about my tuition bill",
        "My bill doesn't look right",
        "I was charged incorrectly on my student account",
        "When is the tuition payment deadline?",
        "I need help paying my university bill",
    ],

    # -------------------------------------------------------------------------
    # 9. SIS ADMINISTRATIVE
    # -------------------------------------------------------------------------
    "sis_administrative": [
        "How do I process admissions applications?",
        "Where do staff run degree audit reports for advisees in the admin system?",
        "I need to manage student records",
        "How do I update a student's academic record?",
        "Where do I process administrative enrollment?",
        "I need to access the admissions system",
        "How do I manage student advising data?",
        "Where do I process degree conferrals?",
        "I need to update registration workflows",
        "How do I manage financial aid processing as an admin?",
        "Where do I access the administrative SIS?",
        "I need to pull student records for reporting",
        "How do I handle academic exceptions in SIS?",
        "Where do I manage batch enrollment?",
        "I need administrative access to student information",
    ],

    # -------------------------------------------------------------------------
    # 10. STUDENT APPOINTMENT SCHEDULER
    # -------------------------------------------------------------------------
    "student_appointment_scheduler": [
        "I want to book an appointment with my advisor",
        "How do I schedule an advising appointment?",
        "I'd like to set up a meeting with my academic advisor",
        "I want to schedule a meeting with my academic advisor",
        "How do I book a meeting with my advisor?",
        "I need to arrange an appointment with my advisor",
        "I want to meet with my academic advisor in person",
        "Schedule an appointment with my academic advisor",
        "Where do I find available advisor time slots?",
        "I need to meet with my academic advisor",
        "How do I schedule a meeting with a success coach?",
        "I want to book time with a peer coach",
        "Where do I sign up for advising?",
        "I need to make an advising appointment",
        "How do I cancel my advising appointment?",
        "I want to reschedule my advisor meeting",
        "Where do I see available advisors?",
        "How do I find my assigned advisor?",
        "I need to talk to someone about my academic plan",
        "Where do I book an appointment with a career coach?",
        "I want to schedule a walk-in with my advisor",
        "How do I set up a virtual advising session?",
        "I need academic advising",
        "Where do I schedule a peer tutoring session?",
        "How do I find a success coach?",
    ],

    # -------------------------------------------------------------------------
    # 11. EMBURSE ENTERPRISE
    # -------------------------------------------------------------------------
    "emburse_enterprise": [
        "I need to submit a travel reimbursement",
        "How do I file an expense report?",
        "Where do I submit my travel expenses?",
        "I need to get reimbursed for a conference trip",
        "How do I reconcile my p-card?",
        "Where do I submit p-card transactions?",
        "I have a meeting expense to report",
        "How do I submit receipts for reimbursement?",
        "Where do I file a travel expense claim?",
        "I need to submit mileage reimbursement",
        "How do I create a new expense report?",
        "Where do I check my reimbursement status?",
        "My travel reimbursement is still pending",
        "How do I attach receipts to my expense report?",
        "I need to submit hotel and airfare expenses",
        "Where is the expense management system?",
        "How do I use Emburse?",
        "I need to process a p-card reconciliation",
    ],

    # -------------------------------------------------------------------------
    # 12. iGPS PLAN
    # -------------------------------------------------------------------------
    "igps_plan": [
        "I want to plan my courses for the next 4 semesters",
        "How do I create an academic plan?",
        "Where do I build my degree roadmap?",
        "I need to plan which classes to take next year",
        "How do I use iGPS?",
        "I want to explore degree maps",
        "Where do I add courses to my shopping cart?",
        "How do I plan my semester schedule?",
        "I need a long-term course plan",
        "Where do I see my degree progress?",
        "I want to map out my remaining requirements",
        "How do I search for classes in iGPS?",
        "Where do I plan my course sequence?",
        "I need to see what courses I have left",
        "How do I track my degree completion?",
        "I want to plan courses for multiple semesters",
        "Where do I explore what classes to take?",
        "How do I create a shopping cart for registration?",
        "I need to plan my academic path",
        "I want to do a degree audit",
        "Where do I see my degree audit?",
        "How do I check my degree audit for my major?",
        "I need to run a degree audit to see what I still need",
        "Where do I view my academic requirements audit?",
        "Show me my degree audit progress",
        "I want to see which degree requirements I've completed",
    ],

    # -------------------------------------------------------------------------
    # 13. IU PRINT (MOBILE)
    # -------------------------------------------------------------------------
    "iu_print_mobile": [
        "I need to print a document on campus",
        "How do I print from my phone?",
        "Where do I upload a document to print?",
        "I want to use mobile printing",
        "How do I release a print job?",
        "Where are the campus printers?",
        "I need to print my assignment",
        "How do I send a document to a campus printer?",
        "Where do I pick up my print job?",
        "I want to print something from my laptop",
        "How does IU mobile printing work?",
        "I need to print a PDF on campus",
        "Where do I print wirelessly at IU?",
        "How do I check my print balance?",
        "I sent a print job but can't find it",
        "I need to print double-sided",
        "Where is the nearest printer on campus?",
        "How do I print in color on campus?",
    ],

    # -------------------------------------------------------------------------
    # 14. IU SCHOLARSHIPS
    # -------------------------------------------------------------------------
    "iu_scholarships": [
        "What scholarships does IU offer?",
        "How do I apply for a scholarship?",
        "Where do I find available scholarships?",
        "I want to browse IU scholarships",
        "How do I search for scholarships?",
        "Where is the scholarship application portal?",
        "I need to apply for financial awards",
        "How do I check my scholarship status?",
        "Are there any scholarships for my major?",
        "Where do I find IU Foundation scholarships?",
        "I want to see what scholarships I qualify for",
        "How do I apply for merit scholarships?",
        "Where do I manage my scholarship applications?",
        "I need to find funding opportunities",
        "How do I renew my scholarship?",
        "What are the scholarship deadlines?",
        "Where is AcademicWorks?",
        "I want to apply for need-based scholarships",
        "How do I find departmental scholarships?",
        "Are there scholarships for graduate students?",
        "I need to check if I got a scholarship",
    ],

    # -------------------------------------------------------------------------
    # 15. ADVISING RECORDS (AdRx)
    # -------------------------------------------------------------------------
    "advising_records": [
        "Where do I access advising records?",
        "How do I view student success data?",
        "I need to check retention tracking for my advisees",
        "Where is the advising data hub?",
        "How do I use AdRx?",
        "I need to pull up a student's advising history",
        "Where do I access the faculty advising system?",
        "How do I track student completion goals?",
        "I need advising data for my department",
        "Where do I log an advising interaction?",
        "How do I view student retention metrics?",
        "I need to check my advisee's progress",
        "Where do I find student success metrics?",
        "How do I access the advising action center?",
        "I want to review student advising notes",
    ],

    # -------------------------------------------------------------------------
    # 16. BUY/SELL/TRADE (IU CLASSIFIEDS)
    # -------------------------------------------------------------------------
    "buy_sell_trade": [
        "I want to sell my old textbooks",
        "Where do I post something for sale on campus?",
        "How do I find a roommate?",
        "I need a tutor for my class",
        "Where are the IU classifieds?",
        "I want to buy used furniture from another student",
        "How do I list an item for sale?",
        "Where do I find campus marketplace listings?",
        "I need to find someone selling a bike",
        "How do I post a classified ad at IU?",
        "I want to sell my old laptop",
        "Where do I look for roommate postings?",
        "I need to find a sublease",
        "How do I browse items for sale on campus?",
        "I want to trade textbooks with someone",
        "Where can I find free stuff on campus?",
        "I need to sell my parking pass",
        "How do I find a tutor on the IU marketplace?",
    ],

    # -------------------------------------------------------------------------
    # 17. VIEW UNOFFICIAL TRANSCRIPT
    # -------------------------------------------------------------------------
    "view_unofficial_transcript": [
        "Where can I view my unofficial transcript?",
        "How do I see my academic transcript?",
        "I need to check my transcript",
        "Where do I print my unofficial transcript?",
        "I want to review my grades history",
        "How do I access my academic record?",
        "I need my transcript for a job application",
        "Where do I download my unofficial transcript?",
        "I want to see all my past grades",
        "How do I view my complete academic history?",
        "I need to check my transcript before ordering an official one",
        "Where do I pull up my transcript online?",
        "I want to see my semester-by-semester grades",
        "How do I get a copy of my transcript?",
        "I need to view my academic transcript online",
        "Where can I see my full grade history?",
        "I need a record of my GPA for a job application",
        "Where do I find my GPA history?",
        "I need proof of my cumulative GPA",
        "I want to see my GPA across all semesters",
        "Where do I view my GPA history?",
        "I need my GPA record for graduate school",
        "How do I view my complete GPA history?",
    ],

    # -------------------------------------------------------------------------
    # 18. HRMS PORTAL
    # -------------------------------------------------------------------------
    "hrms_portal": [
        "Where do I process HR documents?",
        "How do I submit an eDoc?",
        "I need to update employee records in HRMS",
        "Where is the HRMS eDocs system?",
        "How do I process a personnel document?",
        "I need to submit an HR electronic document",
        "Where do I manage employee information in PeopleSoft?",
        "How do I access HRMS?",
        "I need to process a hiring eDoc",
        "Where do I update personnel records?",
        "How do I submit a position change document?",
        "I need to access PeopleSoft HRMS",
        "Where do I process employee status changes?",
        "How do I create an HR eDoc?",
        "I need to update an employee's record",
    ],

    # -------------------------------------------------------------------------
    # 19. W-2 TAX FORM
    # -------------------------------------------------------------------------
    "w2_tax_form": [
        "Where do I download my W-2 tax form?",
        "How do I access my W2?",
        "I need my tax form from IU",
        "Where do I find my W-2 for this year?",
        "How do I view my year-end tax document?",
        "I need to print my W-2",
        "Where do I get my IRS W-2 form?",
        "How do I access my previous year's W-2?",
        "I need my W2 for filing taxes",
        "Where is my tax form?",
        "How do I find my W-2 from last year?",
        "I need to download my tax documents from IU",
        "Where do I view my W-2 online?",
        "I can't find my W-2 form",
        "How do I get a copy of my W-2?",
        "I need my W2 for my tax return",
    ],

    # -------------------------------------------------------------------------
    # 20. IU DINING MEAL PLANS
    # -------------------------------------------------------------------------
    "iu_dining_meal_plans": [
        "I want to buy a meal plan",
        "How do I purchase a dining plan?",
        "Where do I add dining dollars?",
        "I need to change my meal plan",
        "How do I check my meal plan balance?",
        "Where do I see my dining transactions?",
        "I want to upgrade my meal plan",
        "How much dining dollars do I have left?",
        "Where do I sign up for a meal plan?",
        "I need to view my meal swipe history",
        "How do I switch to a different meal plan?",
        "Where do I manage my campus dining plan?",
        "I want to see meal plan options",
        "How do I add more money to my dining account?",
        "I need to check how many meal swipes I have",
        "Where do I purchase dining dollars?",
        "What meal plans are available?",
        "I want to cancel my meal plan",
        "Where do I find the cafeteria meal plan?",
        "How do I sign up for a cafeteria dining plan?",
        "I want to know about dining hall meal plans",
        "wher do i find the cafeteria meel paln",
        "cafeteria meal plan options",
        "dining hall food plan",
        "Where do I get a cafeteria plan for the semester?",
    ],

    # -------------------------------------------------------------------------
    # 21. 25LIVEPRO
    # -------------------------------------------------------------------------
    "25livepro": [
        "I need to book a conference room for a meeting",
        "How do I reserve a room on campus?",
        "Where do I schedule a classroom?",
        "I want to book a meeting room",
        "How do I reserve space for an event?",
        "Where do I schedule a room for my department?",
        "I need to reserve a lecture hall",
        "How do I check room availability?",
        "Where do I book event space on campus?",
        "I need to schedule a classroom for a workshop",
        "How do I reserve a conference room?",
        "Where do I manage room reservations?",
        "I want to schedule a space for a student event",
        "How do I cancel a room reservation?",
        "Where do I find available rooms for a meeting?",
        "I need to book a room for a presentation",
        "How do I request a room through 25Live?",
        "Where do I reserve campus resources?",
    ],

    # -------------------------------------------------------------------------
    # 22. HOUSING SERVICE CENTER
    # -------------------------------------------------------------------------
    "housing": [
        "Where do I apply for student housing?",
        "How do I submit a housing application?",
        "I want to live on campus",
        "Where do I sign up for a dorm room?",
        "How do I apply for residence hall housing?",
        "I need to find student housing",
        "Where do I check my housing application status?",
        "I want to apply for on-campus housing",
        "How do I select a room in the residence hall?",
        "Where do I manage my housing assignment?",
        "I need to request a room change",
        "How do I apply for housing at IU?",
        "Where is the housing portal?",
        "I want to view available dorm rooms",
        "How do I choose my roommate for housing?",
        "I need to cancel my housing application",
        "Where do I check my room assignment?",
        "How do I extend my housing contract?",
    ],

    # -------------------------------------------------------------------------
    # 23. FACULTY CENTER
    # -------------------------------------------------------------------------
    "faculty_center": [
        "Where do I submit grades for my students?",
        "How do I enter final grades?",
        "I need to view my class roster",
        "Where do I print my student roster?",
        "How do I check my teaching schedule?",
        "I want to see my class enrollment numbers",
        "Where do I view the waitlist for my course?",
        "How do I manage my course sections?",
        "I need to submit midterm grades",
        "Where do I access faculty tools?",
        "How do I view student enrollment in my class?",
        "I need to post grades for the semester",
        "Where do I see my assigned courses?",
        "How do I check how many students are in my class?",
        "I need to download my class roster",
        "Where do I manage waitlisted students?",
        "How do I access the faculty grading system?",
        "I want to view my teaching assignments",
    ],

    # -------------------------------------------------------------------------
    # 24. DUO PUSH (TWO-STEP LOGIN)
    # -------------------------------------------------------------------------
    "duo_push": [
        "I am having trouble with two-factor authentication",
        "How do I set up Duo on my new phone?",
        "I can't receive Duo push notifications",
        "Where do I manage my Duo devices?",
        "My Duo authentication isn't working",
        "How do I add a new device to Duo?",
        "I got a new phone and need to set up Duo again",
        "Where do I configure two-step login?",
        "How do I verify my login with Duo?",
        "I'm locked out because of Duo",
        "How do I change my default Duo device?",
        "I need to remove an old device from Duo",
        "Where do I manage my two-factor authentication?",
        "Duo keeps timing out",
        "How do I use Duo without a smartphone?",
        "I need a Duo bypass code",
        "My Duo app stopped working after an update",
        "How do I re-activate Duo push?",
        "My phone broke and I can't complete two-step login",
        "I lost my phone and can't log in with Duo",
        "My phone is broken so I can't do two-factor authentication for IU",
        "I can't access my account because my Duo device is gone",
        "I dropped my phone and now two-step login doesn't work",
        "Phone is damaged and I'm locked out of two-step login",
    ],

    # -------------------------------------------------------------------------
    # 25. CAMPUS MAP AND DIRECTIONS
    # -------------------------------------------------------------------------
    "campus_map": [
        "How do I find a building on campus?",
        "Where is the campus map?",
        "I need directions to a building",
        "How do I get to the library?",
        "Where is the student union located?",
        "I need to find a classroom building",
        "How do I navigate campus?",
        "Where do I find a map of IU Bloomington?",
        "I'm lost on campus and need directions",
        "How do I get to the admissions building?",
        "Where is the closest parking garage?",
        "I need to find the gym on campus",
        "How do I find a specific building at IU?",
        "Where is the business school building?",
        "I need a campus map",
        "How do I get directions between buildings?",
        "Where is Ballantine Hall?",
        "I need to find the health center on campus",
        "Where is the rec center on campus?",
        "How do I find the recreational sports center?",
        "Where is the SRSC at IU Bloomington?",
        "I need to find the campus recreation center",
        "Where is the IU gym or fitness center located?",
        "Find the rec center location",
    ],

    # -------------------------------------------------------------------------
    # 26. FINANCIAL AID ASSISTANCE
    # -------------------------------------------------------------------------
    "financial_aid_assistance": [
        "How do I apply for financial aid?",
        "Where do I complete my FAFSA?",
        "I need help with the FAFSA application",
        "What financial aid options are available?",
        "I want to apply for student loans",
        "Where do I find information about grants?",
        "How do I accept my financial aid package?",
        "I need to apply for federal student aid",
        "Where do I get help with financial aid?",
        "How do I appeal my financial aid decision?",
        "I need more funding for college",
        "Where do I apply for a Pell Grant?",
        "How do I verify my FAFSA information?",
        "I want to learn about work-study options",
        "Where do I find loan repayment information?",
        "How do I apply for need-based aid?",
        "I need to understand my financial aid offer",
        "Where do I submit financial aid documents?",
        "I want to view my financial aid package",
        "I need to see my financial aid award details",
        "Where do I find my financial aid offer letter?",
        "I want to review my federal aid package",
        "How do I see what financial aid I was awarded?",
        "Where do I view my aid package details?",
    ],

    # -------------------------------------------------------------------------
    # 27. UITS SUPPORT CENTER
    # -------------------------------------------------------------------------
    "uits_support": [
        "My laptop is not connecting to IU wifi",
        "I need IT help",
        "How do I contact tech support?",
        "I'm having computer problems",
        "Where do I get help with software?",
        "My internet isn't working on campus",
        "I need to install software from IU",
        "How do I connect to eduroam?",
        "My computer has a virus",
        "I can't access an IU website",
        "Where do I get technical support?",
        "How do I reset my IU password?",
        "I need help setting up my laptop for IU",
        "My VPN isn't working",
        "How do I contact UITS?",
        "I need help with IU software",
        "Where do I report a technical issue?",
        "My account is locked and I need IT help",
        "How do I get support for classroom technology?",
        "I need to download Microsoft Office from IU",
        "I need IT support for my laptop",
        "My laptop has a technical issue and I need help from IT",
        "Where do I get tech support for my computer?",
        "I need UITS help for my laptop",
        "IT support for a personal laptop at IU",
        "My laptop isn't working and I need technical help",
    ],

    # -------------------------------------------------------------------------
    # 28. CREDIT TRANSFER SERVICE
    # -------------------------------------------------------------------------
    "credit_transfer": [
        "I want to check if my transfer credits apply to IU",
        "How do I see if my courses transfer?",
        "Where do I check course equivalencies?",
        "I'm transferring from another college to IU",
        "How do I evaluate my transfer credits?",
        "Will my AP credits count at IU?",
        "Where do I see how my credits transfer?",
        "I need to check transfer credit evaluation",
        "How do my community college classes transfer to IU?",
        "Where do I look up course equivalency?",
        "I want to know if my courses from another school count",
        "How do I transfer credits from another university?",
        "Where is the credit transfer tool?",
        "Do my dual enrollment credits transfer to IU?",
        "I need to check if IU accepts my courses",
        "How do I find out what transfers to IU?",
    ],

    # -------------------------------------------------------------------------
    # 30. BUS SCHEDULE AND ROUTES
    # -------------------------------------------------------------------------
    "bus_schedule": [
        "What bus routes go near the library?",
        "Where do I find the bus schedule?",
        "How do I get to campus by bus?",
        "I need to check the bus timing",
        "Where do I find Bloomington Transit routes?",
        "Is there a bus that goes to the mall?",
        "How do I ride the bus for free as a student?",
        "Where is the nearest bus stop?",
        "What time does the campus bus come?",
        "I need to check the transit schedule",
        "How do I find bus routes near my apartment?",
        "Where do I see the bus map?",
        "I want to know the bus schedule for Route 6",
        "How late do the buses run?",
        "Is there weekend bus service?",
        "Where do I find campus transport options?",
        "I need to get to the airport by bus",
        "How do I take the bus from campus to downtown?",
    ],

    # -------------------------------------------------------------------------
    # 31. CONFLUENCE
    # -------------------------------------------------------------------------
    "confluence": [
        "Where do I find project documentation?",
        "How do I access the team wiki?",
        "I need to read the department knowledge base",
        "Where is Confluence?",
        "How do I create a new Confluence page?",
        "I need to update documentation on Confluence",
        "Where do I find team meeting notes?",
        "How do I search for a page in Confluence?",
        "I need to collaborate on a document with my team",
        "Where is the internal knowledge base?",
        "How do I share a page on Confluence?",
        "I need to access project pages",
        "Where do I find process manuals?",
        "How do I edit a Confluence wiki page?",
        "I need to create documentation for my project",
    ],

    # -------------------------------------------------------------------------
    # 32. RESEARCH DESKTOP
    # -------------------------------------------------------------------------
    "research_desktop": [
        "I need to access IU supercomputing resources",
        "How do I use the research desktop?",
        "Where do I access Carbonate?",
        "I want to run jobs on the supercomputer",
        "How do I connect to remote research computing?",
        "I need to use HPC resources at IU",
        "Where do I access the graphical supercomputing interface?",
        "How do I transfer data to the research environment?",
        "I need remote access to computing resources",
        "Where do I use the virtual research desktop?",
        "How do I access high-performance computing?",
        "I need to run a simulation on IU's supercomputer",
        "Where do I submit batch jobs?",
        "How do I get started with research computing at IU?",
        "I need access to GPU computing resources",
    ],

    # -------------------------------------------------------------------------
    # 33. RT PROJECTS
    # -------------------------------------------------------------------------
    "rt_projects": [
        "Where do I request HPC access?",
        "How do I apply for research computing resources?",
        "I need storage allocation for my research project",
        "Where do I manage my research technology project?",
        "How do I request access to research systems?",
        "I need to create a new research computing project",
        "Where do I manage HPC allocations?",
        "How do I get access to IU storage systems?",
        "I need to request research technology resources",
        "Where is RT Projects?",
        "How do I manage my research computing allocations?",
        "I need to add team members to my research project",
        "Where do I check my HPC allocation usage?",
        "How do I renew my research computing access?",
        "I need to request more storage for my project",
    ],
    # 34. EVENTS CALENDAR
    "events_calendar": [
        "What events are happening on campus this week?",
        "What events are happening on campus?",
        "Are there any career fairs coming up?",
        "Is there a career fair coming up?",
        "Where can I find a list of IU campus events?",
        "Where do I find campus events?",
        "I want to see upcoming workshops at IU",
        "Where do I find workshop listings?",
        "Is there anything going on at IU this weekend?",
        "Is there anything happening on campus this weekend?",
        "How do I find cultural events on campus?",
        "I'm looking for activities happening at Indiana University",
        "How do I see what activities are happening this week?",
        "What student events are scheduled this month?",
        "I want to find student activities",
        "Are there any networking events for students?",
        "How do I find networking events at IU?",
        "I want to see the IU events calendar",
        "Where is the IU events calendar?",
        "Where can I find IU sports and recreation events?",
        "What seminars are coming up at IU?",
        "Where do I see upcoming lectures and talks?",
        "I need the IU campus activities schedule",
        "Are there any concerts or performances at IU soon?",
        "Where do I check for upcoming concerts at IU?",
        "I want to find out about guest lectures at IU",
        "How do I find out about campus activities?",
        "I'm looking for club events at Indiana University",
        "Where do I find club events?",
        "What community events does IU host?",
        "I want to attend an IU open house or info session",
        "Where do I find a list of university-sponsored events?",
        "I need to see the academic calendar events",
        "Are there any volunteer opportunities or events at IU?",
        "How do I find volunteer opportunities on campus?",
        "What orientation events are scheduled?",
        "I want to find out about department-hosted events",
        "I want to browse campus events",
        "I want to see upcoming IU events",
        "I want to see what's going on at IU",
        "Are there any free events on campus?",
        "Show me what's happening around IU campus",
    ],

    # -------------------------------------------------------------------------
    # OUT-OF-SCOPE catch-all
    # Queries here are valid IU-adjacent topics that still have NO matching
    # digital application. Tier 1 matching this route triggers an immediate
    # rejection before any wrong agent is returned.
    # -------------------------------------------------------------------------
    "__out_of_scope__": [
        # Food delivery (not the same as IU dining meal plans)
        "I need a pizza delivered to my dorm",
        "order food delivery to my room",
        "get DoorDash delivered on campus",
        "order UberEats to my dorm",
        "food delivery near campus",
        "order takeout to my residence hall",
        # Parking
        "appeal my parking ticket",
        "contest a parking ticket from IU",
        "pay a parking fine at IU",
        "how do I fight a parking ticket",
        "get a parking permit at IU",
        "where do I buy a parking pass",
        "IU parking permit application",
        "dispute a parking citation",
        # Facilities / maintenance
        "report a broken heater in my dorm",
        "dorm maintenance request",
        "fix the plumbing in my residence hall",
        "report a facilities issue on campus",
        "broken light in my building",
        # Campus services with no app
        "what are the gym hours",
        "IU recreation center hours",
        "campus pool hours",
        "what time does the dining hall close",
        "campus food hours",
        "when does the library close",
        "lost and found on campus",
        "I lost my CrimsonCard",
        # Academic processes with no app
        "appeal my academic dismissal",
        "appeal my suspension from IU",
        "file a grade appeal",
        "submit an academic grievance",
        "request an incomplete grade from my professor",
        # General campus info with no app
        "campus construction updates",
        "road closures near campus",
        "campus emergency alert",
        "IU weather cancellation policy",
    ],

}


# ---------------------------------------------------------------------------
# Quick stats
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    total = sum(len(v) for v in ROUTE_UTTERANCES.values())
    print(f"Agents:     {len(ROUTE_UTTERANCES)}")
    print(f"Utterances: {total}")
    print(f"Average:    {total / len(ROUTE_UTTERANCES):.1f} per agent")
    print()
    for agent_id, utterances in ROUTE_UTTERANCES.items():
        print(f"  {agent_id:<35} {len(utterances):>3} utterances")
