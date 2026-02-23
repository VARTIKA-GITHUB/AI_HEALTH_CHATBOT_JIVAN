from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from dotenv import load_dotenv
load_dotenv()

import streamlit as st
import os
import google.generativeai as genai
from PIL import Image 


#configure api key
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=GOOGLE_API_KEY)

#initialise session state
if 'health_profile' not in st.session_state:
    st.session_state.health_profile={
        'goals':'Lose 10 pounds in 3 months\nImprove cardiovascular heatlh',
        'conditions':'None',
        'routines':'30-min walk 3x/week',
        'preferences':'Vegetarian\nLow carbs',
        'restrictions':'No dairy\n No nuts'
    }
#function to get Gemini response
def get_gemini_response(input_prompt,image_data=None):
    model=genai.GenerativeModel('gemini-2.5-flash')

    content=[input_prompt]

    if image_data:
        content.extend(image_data)

    try:
        response=model.generate_content(content)
        return response.text
    except Exception as e:
        return f"Error geenrating responses: {str(e)}"
    
def input_image_setup(uploaded_file):
    if uploaded_file is not None:
        bytes_data=uploaded_file.getvalue()
        image_parts=[{
            "mime_type":uploaded_file.type,
            "data":bytes_data
        }]
        return image_parts
    return None
def generate_pdf(content):
    file_path = "meal_plan_report.pdf"
    doc = SimpleDocTemplate(file_path)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("AI Health Companion Report", styles["Heading1"]))
    elements.append(Spacer(1, 0.2 * inch))

    if "bmi" in st.session_state:
        elements.append(Paragraph(f"BMI: {st.session_state['bmi']:.2f}", styles["Normal"]))
        elements.append(Paragraph(f"Category: {st.session_state['bmi_category']}", styles["Normal"]))
        elements.append(Spacer(1, 0.2 * inch))

    elements.append(Paragraph("Personalised Meal Plan:", styles["Heading2"]))
    elements.append(Spacer(1, 0.2 * inch))

    elements.append(Paragraph(content.replace("\n", "<br/>"), styles["Normal"]))

    doc.build(elements)
    return file_path

# App layout
st.set_page_config(page_title="JIVAN",layout="wide")
st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(to right, #f8ffae, #43c6ac);
    }

    h1, h2, h3 {
        color: #2c3e50;
    }

    .stButton>button {
        background-color: #2c3e50;
        color: white;
        border-radius: 10px;
        padding: 10px 20px;
    }

    .stButton>button:hover {
        background-color: #16a085;
        color: white;
    }

    .css-1d391kg {  /* Sidebar */
        background-color: #f4f6f7;
    }
    </style>
""", unsafe_allow_html=True)
st.markdown("<h1 style='text-align:center;'>🤖 JIVAN</h1>", unsafe_allow_html=True)

#sidebar for health profile
with st.sidebar:
    st.subheader("Your Health Profile 👩🏻‍⚕️")

    health_goals=st.text_area("Health Goals",value=st.session_state.health_profile['goals'])
    medical_conditions=st.text_area("Medical Conditions",value=st.session_state.health_profile['conditions'])
    fitness_routines=st.text_area("Fitness Routines",value=st.session_state.health_profile['routines'])
    food_preferences=st.text_area("Food Preferences",value=st.session_state.health_profile['preferences'])
    restrictions=st.text_area("Dietary Restrictions",value=st.session_state.health_profile['restrictions'])

    st.markdown("---")
    st.subheader("Body Metrics 📊")

    age = st.number_input("Age", min_value=1, max_value=100, value=21)
    height = st.number_input("Height (cm)", min_value=50.0, max_value=250.0, value=160.0)
    weight = st.number_input("Weight (kg)", min_value=20.0, max_value=200.0, value=55.0)

    if st.button("Calculate BMI"):
        height_m = height / 100
        bmi = weight / (height_m ** 2)

        if bmi < 18.5:
            category = "Underweight"
        elif 18.5 <= bmi < 24.9:
            category = "Normal weight"
        elif 25 <= bmi < 29.9:
            category = "Overweight"
        else:
            category = "Obese"

        st.success(f"BMI: {bmi:.2f} ({category})")

        st.session_state["bmi"] = bmi
        st.session_state["bmi_category"] = category

    

    if st.button("Update Profile"):
        st.session_state.health_profile={
            'goals':health_goals,
            'conditions':medical_conditions,
            'routines':fitness_routines,
            'preferences':food_preferences,
            'restrictions':restrictions
        }
        st.success("Profile Updated!")

# Main content area
tab1, tab2, tab3= st.tabs(["Meal Planning","Food Analysis","Health Insights"])
with tab1:
    st.subheader("Personalised Meal Planning")
    col1,col2=st.columns(2)

    with col1:
        st.write("### Your Current Needs")
        user_input=st.text_area("Describe any specific requirements for your meal",placeholder="e.g.,'I need quick meals for workout'")

    with col2:
        st.write("###Your Health Profile")
        st.json(st.session_state.health_profile)
    if st.button("Generate Personalised Meal Plan"):
        if not any(st.session_state.health_profile.values()):
            st.warning("Please complete your health profile in the sidebar first!")
        else:
            with st.spinner("Creating your personalised meal plan..."):
                #Construct the prompt
                prompt=f"""
                Create a personalised meal plan based on the following health preferences 
                
                Health Goals:{st.session_state.health_profile['goals']}
                Medical Conditions:{st.session_state.health_profile['conditions']}
                Fitness Routines:{st.session_state.health_profile['routines']}
                Food Preferences:{st.session_state.health_profile['preferences']}
                Dietary restrictions:{st.session_state.health_profile['restrictions']}
                BMI: {st.session_state.get('bmi', 'Not Calculated')}
                BMI Category: {st.session_state.get('bmi_category', 'Not Available')}

                Additional requirements:{user_input if user_input else "None "}
                
                Provide:
                1. A 7-day meal plan with breakfast , lunch,dinner, and snacks
                2. Nutritional breakdown for each day(calories, macros)
                3. Contextual explanations for why each meal was chosen
                4. Shopping list organised by category
                5. Preparation tips and time-saving suggestions
                
                Format the output clearly with headings and bullet points."""

                response=get_gemini_response(prompt)

                st.subheader("Your Personalised Meal Plan")
                st.markdown(response)

                #add download button
                pdf_path = generate_pdf(response)
                with open(pdf_path, "rb") as f:
                  
                   st.download_button(
                   label="Download PDF Report",
                   data=f,
                   file_name="AI_Health_Companion_Report.pdf",
                   mime="application/pdf"
                   )
    
    
with tab2:
    st.subheader("Food Analysis")

    uploaded_file=st.file_uploader("Upload an image of your food", type=["jpg","jpeg","png"])

    if uploaded_file is not None:
        image= Image.open(uploaded_file)
        st.image(image, caption="Uploaded Food image.",use_column_width=True)

        if st.button("Analyze Food"):
            with st.spinner("Analyzing your food....."):
                image_data= input_image_setup(uploaded_file)

                prompt=f"""
                You are an expert nutritionist. Analyze this food image.
                
                provide detailed information about:
                - Estimated calories
                - Macronutrient breakdown
                - Potential health benefits
                - Any concerns based on common dietary restrictions
                - Suggested portion sizes
                
                If the food contains multiple items, analyze each seperately.
                """
                response=get_gemini_response(prompt, image_data)
                st.subheader("Food Anlysis Results")
                st.markdown(response)

with tab3:
    st.subheader("Health Insights")
    health_query=st.text_input("Ask any health/nutrition-related question",placeholder="e.g.,'How can I improve my gut health?'")

    if st.button("Get Expert Insights"):
        if not health_query:
            st.warning("Please enter a health question")
        else:
            with st.spinner("Researching your question..."):
                prompt=f"""
                You are a certified nutrirtionist and health expert.
                Provide detailed, science-backed insights about:
                 {health_query}
                  
                Consider the user's health profile:
                 {st.session_state.health_profile}
                  
                Include:
                 1. Clear explanation of the science
                 2. Practical recommendations
                 3. Any relevant precautions
                 4. Refrences to studies(when applicable)
                 5. Suggested foods/supplements if appropriate
                  
                Use simple language but maintain accuracy. 
                """
                response=get_gemini_response(prompt)
                st.subheader("Expert Helth Insights")
                st.markdown(response)


