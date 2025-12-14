import sys
from pathlib import Path
import os
import json
import streamlit as st
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# ------------------------ RAG Imports ------------------------
from rag.retriever import retrieve_context
from rag.generator import generate_answer
from rag.generator import generate_questions  # <-- NEW IMPORT
from vectorstore.chroma_store import get_chroma_store
from embeddings.embedding_factory import get_embeddings
from ingestion.pipeline import ingest_folder_to_vector_store


# ------------------------ Streamlit Page Config ------------------------
st.set_page_config(
    page_title="AWS Certification Exam Preparation Helper",
    layout="wide",
    page_icon="ui/aws_logo.png"  # <-- AWS logo
)


# ------------------------ Page Title ------------------------
st.title("☁️ AWS Certification Exam Preparation Helper")
st.markdown("---")


# ------------------------ Session State ------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

if "vector_store_busy" not in st.session_state:
    st.session_state.vector_store_busy = False

if "current_page" not in st.session_state:
    st.session_state.current_page = "💬 Chat"

if "generated_questions" not in st.session_state:
    st.session_state.generated_questions = None


# ------------------------ Initialize Vector Store ------------------------
@st.cache_resource(show_spinner=False)
def init_vector_store():
    embeddings = get_embeddings("huggingface")
    vector_store = get_chroma_store(
        collection_name="aws_certification_docs",
        persist_dir="./chroma_db_t0",
        embeddings=embeddings
    )
    return vector_store


vector_store = init_vector_store()


# ------------------------ Sidebar Navigation ------------------------
st.sidebar.title("Navigation")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Select a page:",
    ["💬 Chat", "📝 Generate Questions", "📄 Upload PDFs"],  
    index=["💬 Chat", "📝 Generate Questions", "📄 Upload PDFs"].index(st.session_state.current_page) if st.session_state.current_page in ["💬 Chat", "📝 Generate Questions", "📄 Upload PDFs"] else 0
)

st.session_state.current_page = page

st.sidebar.markdown("---")

# Sidebar info
st.sidebar.info(
    "**How to use:**\n\n"
    "1. **Chat**: Ask questions about AWS services and certification topics\n"
    "2. **Generate Questions**: Create practice exam questions\n"
    "3. **Upload PDFs**: Add new study materials to the knowledge base"
)

# Vector store status
st.sidebar.markdown("---")
st.sidebar.subheader("📊 System Status")
if st.session_state.vector_store_busy:
    st.sidebar.warning("🔄 Updating vector store...")
else:
    st.sidebar.success("✅ System ready")

# Display conversation count
if len(st.session_state.messages) > 0:
    st.sidebar.metric("Conversation Messages", len(st.session_state.messages))


# ------------------------ HELPER FUNCTIONS ------------------------
def parse_quiz_json(quiz_response):
    """Parse the quiz JSON response from LLM"""
    try:
        # Try direct JSON parsing
        questions = json.loads(quiz_response)
        return questions
    except json.JSONDecodeError:
        # Try to extract JSON from markdown code blocks
        import re
        json_match = re.search(r'``````', quiz_response, re.DOTALL)
        if json_match:
            questions = json.loads(json_match.group(1))
            return questions
        
        # Try to find JSON array directly
        json_match = re.search(r'\[.*\]', quiz_response, re.DOTALL)
        if json_match:
            questions = json.loads(json_match.group(0))
            return questions
        
        raise ValueError("Could not parse JSON from response")


def render_question(question, index):
    """Render a single question with its details"""
    
    # Question header with metadata
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.subheader(f"Question {question['question_number']}")
    with col2:
        difficulty = question.get('difficulty', 'N/A')
        difficulty_color = {
            'Easy': '🟢',
            'Medium': '🟡',
            'Hard': '🔴'
        }.get(difficulty, '⚪')
        st.markdown(f"**Difficulty:** {difficulty_color} {difficulty}")
    with col3:
        st.markdown(f"**Type:** {question.get('question_type', 'N/A').title()}")
    
    # Metadata badges
    col1, col2 = st.columns(2)
    with col1:
        exam_domain = question.get('exam_domain', 'N/A')
        st.markdown(f"**📚 Exam Domain:** {exam_domain}")
    with col2:
        aws_services = question.get('aws_services', [])
        if isinstance(aws_services, list):
            services_str = ", ".join(aws_services) if aws_services else "N/A"
        else:
            services_str = str(aws_services)
        st.markdown(f"**☁️ AWS Services:** {services_str}")
    
    st.markdown("---")
    
    # Question text
    st.markdown(f"**{question['question_text']}**")
    st.markdown("")
    
    # Options
    options = question.get('options', [])
    for option in options:
        st.markdown(f"{option}")
    
    st.markdown("")
    
    # Answer and Explanation buttons in columns
    col1, col2, col3 = st.columns([1, 1, 4])
    
    with col1:
        show_answer_key = f"show_answer_{index}"
        if show_answer_key not in st.session_state:
            st.session_state[show_answer_key] = False
        
        if st.button("👁️ View Answer", key=f"answer_btn_{index}", use_container_width=True):
            st.session_state[show_answer_key] = not st.session_state[show_answer_key]
    
    with col2:
        show_explanation_key = f"show_explanation_{index}"
        if show_explanation_key not in st.session_state:
            st.session_state[show_explanation_key] = False
        
        if st.button("💡 View Explanation", key=f"explanation_btn_{index}", use_container_width=True):
            st.session_state[show_explanation_key] = not st.session_state[show_explanation_key]
    
    # Display answer if toggled
    if st.session_state.get(show_answer_key, False):
        correct_answers = question.get('correct_answers', [])
        if isinstance(correct_answers, list):
            answers_str = ", ".join(correct_answers)
        else:
            answers_str = str(correct_answers)
        st.success(f"✅ **Correct Answer(s):** {answers_str}")
    
    # Display explanation if toggled
    if st.session_state.get(show_explanation_key, False):
        explanation = question.get('explanation', 'No explanation provided.')
        st.info(f"💡 **Explanation:** {explanation}")
    
    st.markdown("---")


# ------------------------ PAGE ROUTING ------------------------

# ============================================================
# PAGE 1: CHAT
# ============================================================
if page == "💬 Chat":
    st.header("💬 Chat with AWS Assistant")
    st.markdown("Ask questions about AWS services, architectures, and certification exam topics.")
    
    if st.session_state.vector_store_busy:
        st.warning("⚠️ Vector store is being updated. Chat is temporarily disabled.")
    else:
        # Create two columns for better layout
        col1, col2 = st.columns([6, 1])
        
        with col2:
            # Reset button (aligned to the right)
            if st.button("🗑️ Reset Chat", use_container_width=True):
                st.session_state.messages = []
                st.rerun()
        
        st.markdown("---")
        
        # Display previous messages
        if len(st.session_state.messages) == 0:
            st.info(
                "👋 Welcome! I'm your AWS certification assistant. "
                "Ask me anything about AWS services, best practices, or exam preparation."
            )
        
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        
        # Chat input at the bottom
        user_query = st.chat_input("Ask about AWS services or exam topics...")
        
        if user_query:
            # Display user message
            with st.chat_message("user"):
                st.markdown(user_query)
            
            # Build conversation context (last 6 messages)
            conversation_context = "\n".join(
                f"{m['role']}: {m['content']}"
                for m in st.session_state.messages[-6:]
            )
            
            # Show spinner while processing
            with st.spinner("Thinking..."):
                # Retrieve relevant context
                docs, context = retrieve_context(vector_store, user_query)
                
                # Generate answer
                answer = generate_answer(user_query, context, conversation_context)
            
            # Display assistant message
            with st.chat_message("assistant"):
                st.markdown(answer)
            
            # Append to session state
            st.session_state.messages.extend([
                {"role": "user", "content": user_query},
                {"role": "assistant", "content": answer}
            ])
            
            # Rerun to update the display
            st.rerun()


# ============================================================
# PAGE 2: GENERATE QUESTIONS
# ============================================================
elif page == "📝 Generate Questions":
    st.header("📝 Generate AWS Certification Practice Questions")
    st.markdown(
        "Generate realistic AWS certification exam questions on any topic. "
        "Practice with questions that mirror the actual exam format and difficulty."
    )
    
    st.markdown("---")
    
    # Input form
    col1, col2 = st.columns([2, 1])
    
    with col1:
        topic = st.text_input(
            "Enter AWS Topic or Service",
            placeholder="e.g., Amazon S3, VPC, Lambda, Well-Architected Framework",
            help="Specify the AWS service or topic you want to practice"
        )
    
    with col2:
        num_questions = st.number_input(
            "Number of Questions",
            min_value=1,
            max_value=20,
            value=5,
            help="How many questions to generate (1-20)"
        )
    
    # Generate button
    if st.button("🎯 Generate Questions", type="primary", use_container_width=False):
        if not topic:
            st.error("⚠️ Please enter a topic or AWS service")
        else:
            with st.spinner(f"Generating {num_questions} questions about {topic}... This may take a moment."):
                try:
                    # Retrieve context from vector store
                    docs, context = retrieve_context(vector_store, topic)
                    
                    # Generate quiz
                    quiz_response = generate_questions(topic, num_questions, context)
                    
                    # Parse JSON response
                    questions = parse_quiz_json(quiz_response)
                    
                    # Store in session state
                    st.session_state.generated_questions = {
                        'topic': topic,
                        'questions': questions,
                        'num_questions': len(questions)
                    }
                    
                    st.success(f"✅ Successfully generated {len(questions)} questions!")
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"❌ Error generating questions: {str(e)}")
                    st.info("Please try again or modify your topic.")
    
    # Display generated questions
    if st.session_state.generated_questions:
        st.markdown("---")
        
        quiz_data = st.session_state.generated_questions
        
        # Quiz header
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.markdown(f"### 📚 Topic: {quiz_data['topic']}")
        with col2:
            st.metric("Total Questions", quiz_data['num_questions'])
        with col3:
            if st.button("🔄 Generate New Quiz"):
                st.session_state.generated_questions = None
                st.rerun()
        
        st.markdown("---")
        
        # Display each question
        questions = quiz_data['questions']
        
        for idx, question in enumerate(questions):
            render_question(question, idx)
        
        # Summary at the end
        st.markdown("---")
        st.markdown("### 📊 Quiz Summary")
        
        # Calculate statistics
        total = len(questions)
        single_answer = sum(1 for q in questions if q.get('question_type') == 'single')
        multiple_answer = sum(1 for q in questions if q.get('question_type') == 'multiple')
        
        difficulty_counts = {
            'Easy': sum(1 for q in questions if q.get('difficulty') == 'Easy'),
            'Medium': sum(1 for q in questions if q.get('difficulty') == 'Medium'),
            'Hard': sum(1 for q in questions if q.get('difficulty') == 'Hard')
        }
        
        # Display summary
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Single Answer", single_answer)
        with col2:
            st.metric("Multiple Answer", multiple_answer)
        with col3:
            st.metric("Easy", f"{difficulty_counts['Easy']} 🟢")
        with col4:
            st.metric("Medium", f"{difficulty_counts['Medium']} 🟡")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Hard", f"{difficulty_counts['Hard']} 🔴")
    
    else:
        st.info("👆 Enter a topic and click 'Generate Questions' to create practice questions")
    
    # Tips section
    st.markdown("---")
    with st.expander("💡 Tips for effective practice"):
        st.markdown("""
        - **Focus on weak areas**: Generate questions on topics you find challenging
        - **Mix difficulty levels**: Practice with Easy, Medium, and Hard questions
        - **Understand explanations**: Don't just memorize answers, understand the reasoning
        - **Real exam format**: Questions follow actual AWS certification exam patterns
        - **Multiple attempts**: Try answering before viewing the answer
        - **Take notes**: Write down key concepts from explanations
        - **Regular practice**: Generate new questions regularly to reinforce learning
        """)


# ============================================================
# PAGE 3: UPLOAD PDFs & REPOPULATE VECTOR STORE
# ============================================================
elif page == "📄 Upload PDFs":
    st.header("📄 Upload PDFs & Update Vector Store")
    st.markdown(
        "Upload new AWS certification study materials (PDFs) to expand the knowledge base. "
        "The system will automatically process and add them to the vector store."
    )
    
    st.markdown("---")
    
    # Create upload directory if it doesn't exist
    upload_dir = Path("data/new_pdfs")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # File uploader
    uploaded_files = st.file_uploader(
        "Choose PDF files to upload",
        type=["pdf"],
        accept_multiple_files=True,
        help="You can select multiple PDF files at once"
    )
    
    if uploaded_files:
        st.success(f"✅ {len(uploaded_files)} file(s) selected")
        
        # Display uploaded files
        st.subheader("Selected Files:")
        for idx, uploaded_file in enumerate(uploaded_files, 1):
            st.write(f"{idx}. **{uploaded_file.name}** ({uploaded_file.size / 1024:.2f} KB)")
        
        st.markdown("---")
        
        # Create two columns for buttons
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Files", type="primary", use_container_width=True):
                with st.spinner("Saving files..."):
                    saved_files = []
                    for uploaded_file in uploaded_files:
                        save_path = upload_dir / uploaded_file.name
                        with open(save_path, "wb") as f:
                            f.write(uploaded_file.getbuffer())
                        saved_files.append(uploaded_file.name)
                
                st.success(
                    f"✅ {len(saved_files)} file(s) saved to `{upload_dir}`"
                )
                
                # Show saved files
                with st.expander("View saved files"):
                    for file in saved_files:
                        st.write(f"- {file}")
        
        with col2:
            if st.button("🔄 Process & Update Vector Store", type="secondary", use_container_width=True):
                # Check if files are saved first
                pdf_files = list(upload_dir.glob("*.pdf"))
                
                if not pdf_files:
                    st.error("⚠️ No PDF files found. Please save files first.")
                else:
                    st.session_state.vector_store_busy = True
                    
                    with st.spinner("Processing PDFs and updating vector store... This may take a few minutes."):
                        try:
                            # Ingest PDFs and update vector store
                            result = ingest_folder_to_vector_store(str(upload_dir))
                            
                            # Handle different return types
                            if isinstance(result, dict):
                                added_chunks = result.get('added', 0)
                                skipped_chunks = result.get('skipped', 0)
                                total_chunks = result.get('total', 0)
                            else:
                                added_chunks = result
                                skipped_chunks = 0
                                total_chunks = result
                            
                            st.session_state.vector_store_busy = False
                            
                            # Show results
                            st.success("✅ Vector store updated successfully!")
                            
                            # Display statistics
                            col_stat1, col_stat2, col_stat3 = st.columns(3)
                            with col_stat1:
                                st.metric("Total Chunks", total_chunks)
                            with col_stat2:
                                st.metric("New Chunks Added", added_chunks)
                            with col_stat3:
                                st.metric("Duplicates Skipped", skipped_chunks)
                            
                            # Optional: clear chat messages after ingestion
                            if st.checkbox("Clear chat history", value=False):
                                st.session_state.messages = []
                                st.info("ℹ️ Chat history will be cleared on next page visit")
                            
                            # Clean up processed files (optional)
                            if st.checkbox("Delete processed PDFs from upload folder", value=False):
                                for pdf_file in pdf_files:
                                    pdf_file.unlink()
                                st.success("🗑️ Processed PDFs deleted from upload folder")
                        
                        except Exception as e:
                            st.session_state.vector_store_busy = False
                            st.error(f"❌ Error updating vector store: {str(e)}")
    
    else:
        st.info("👆 Upload PDF files using the file uploader above")
    
    st.markdown("---")
    
    # Show existing files in upload directory
    st.subheader("📁 Files in Upload Directory")
    existing_files = list(upload_dir.glob("*.pdf"))
    
    if existing_files:
        st.write(f"Found {len(existing_files)} PDF file(s):")
        
        for idx, file in enumerate(existing_files, 1):
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.write(f"{idx}. {file.name}")
            with col2:
                st.write(f"{file.stat().st_size / 1024:.2f} KB")
            with col3:
                if st.button("🗑️", key=f"delete_{file.name}", help=f"Delete {file.name}"):
                    file.unlink()
                    st.success(f"Deleted {file.name}")
                    st.rerun()
    else:
        st.info("No PDF files found in upload directory")
    
    # Tips section
    st.markdown("---")
    with st.expander("💡 Tips for best results"):
        st.markdown("""
        - **Supported format**: Only PDF files are accepted
        - **File naming**: Use descriptive names for easier management
        - **Content**: Ensure PDFs contain text (not just images)
        - **Size**: Larger files will take longer to process
        - **Duplicates**: The system automatically skips duplicate content
        - **Processing time**: Expect 1-2 minutes per PDF depending on size
        """)
