# from langchain_community.document_loaders import TextLoader
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain_community.vectorstores import FAISS
# from langchain_community.embeddings import OllamaEmbeddings
# from langchain_community.chat_models import ChatOllama
# from langchain.chains import ConversationalRetrievalChain
# from langchain.memory import ConversationBufferMemory


# loader = TextLoader("data.txt")
# docs = loader.load()


# splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
# chunks = splitter.split_documents(docs)


# embeddings = OllamaEmbeddings(model="nomic-embed-text")
# vectorstore = FAISS.from_documents(chunks, embeddings)
# retriever = vectorstore.as_retriever()


# memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)


# llm = ChatOllama(model="llama3.2:3b")


# qa_chain = ConversationalRetrievalChain.from_llm(
#     llm=llm,
#     retriever=retriever,
#     memory=memory
# )



# while True:
#     query = input("You: ")
#     if query.lower() in ["exit", "quit", "bye"]:
#         print("Bot: Goodbye!")
#         break
#     response = qa_chain.invoke(query)
#     print("Bot:", response['answer'])

import os
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS

from langchain_huggingface import HuggingFaceEmbeddings

# ✅ Step 1: Load embedding model
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

# ✅ Step 2: Create basic context database
sample_text = """
Wissen Technology Private Limited is a global technology consulting and solutions company headquartered in Bengaluru, India.
It was founded in 2013 and is part of the Wissen Group. The company provides services in banking, telecom, healthcare, and retail sectors.
"""

text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
docs = text_splitter.create_documents([sample_text])
vectorstore = FAISS.from_documents(docs, embeddings)
retriever = vectorstore.as_retriever()

# ✅ Step 3: Load a small local Hugging Face model (free and fast)
model_name = "google/flan-t5-small"  # smaller, local, works offline
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSeq2SeqLM.from_pretrained(model_name)

nlp = pipeline("text2text-generation", model=model, tokenizer=tokenizer)

# ✅ Step 4: Define chatbot logic
def get_bot_response(user_query):
    try:
        # Retrieve context from the database
        context_docs = retriever.invoke(user_query)
        context = "\n\n".join([d.page_content for d in context_docs])

        prompt = f"""Use the following context to answer the question:
{context}

Question: {user_query}
Answer:"""

        result = nlp(prompt, max_new_tokens=200)
        return result[0]['generated_text']

    except Exception as e:
        print("❌ Error:", e)
        return "Sorry, something went wrong."
