from typing import List, Dict, Any
from langchain_perplexity import ChatPerplexity
from langchain_core.prompts import PromptTemplate
from prompts.aws_qna_prompt import AWS_QNA_PROMPT
from prompts.aws_qg_prompt import AWS_QG_PROMPT

# Function to generate answers for AWS certification exam preparation qna assistant
def generate_answer(query: str, context: str, conversation: str) -> str:
    """ 
        Generates an answer to the given query using the provided context and conversation history.
        Args:
            query (str): The user's question.
            context (str): The relevant AWS documentation context.
            conversation (str): The previous conversation history.
        Returns:    
            str: The generated answer.
    """

    llm = ChatPerplexity(model="sonar", temperature=0)

    prompt = PromptTemplate(
        template=AWS_QNA_PROMPT,
        input_variables=["question", "context", "conversation_history"]
    )

    return llm.invoke(
        prompt.format(
            question=query,
            context=context,
            conversation_history=conversation
        )
    ).content

# Function to generate AWS certification exam questions
def generate_questions(topic: str, num_questions: int, context: str) -> str:
    """ 
        Generates multiple-choice questions for the given topic using the provided context.
        Args:
            topic (str): The topic for which to generate questions.
            num_questions (int): The number of questions to generate.
            context (str): The relevant AWS documentation context.
        Returns:    
            str: The generated questions in JSON format.
    """
    llm = ChatPerplexity(model="sonar", temperature=0)

    prompt = PromptTemplate(
        template=AWS_QG_PROMPT,
        input_variables=["topic", "num_questions", "context"]
    )

    return llm.invoke(
        prompt.format(
            topic=topic,
            num_questions=num_questions,
            context=context
        )
    ).content