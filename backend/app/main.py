from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from app.config import groq_api_key
from app.errors import ChatbotError
from app.services.llm_service import ask_llm

app = FastAPI(title="University FAQ Chatbot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

# Legacy demo endpoints. The React UI keeps separate conversations locally.
chat_history = []


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=2000)


@app.exception_handler(ChatbotError)
async def chatbot_error_handler(request: Request, exc: ChatbotError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/")
def home():
    return {"message": "University FAQ Chatbot API", "groq_configured": bool(groq_api_key())}


@app.post("/chat")
def chat(data: Question):
    response = ask_llm(data.question)
    chat_history.append({"question": data.question, "response": response})
    del chat_history[:-100]
    return {"response": response}


@app.get("/history")
def get_history():
    return {"history": chat_history}


@app.delete("/history")
def clear_history():
    chat_history.clear()
    return {"message": "Historique supprimé avec succès"}
