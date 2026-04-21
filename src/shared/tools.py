import os 
import requests 
from dotenv import load_dotenv

load_dotenv()

def search_company(query:str)->str:
    #Authenticate
    api_key=os.getenv("TAVILY_API_KEY")
  
    response=requests.post(
    "https://api.tavily.com/search",
    json={
        "api_key":api_key,
        "query":query,
        "max_results":5
        }
    )

    results=response.json().get("results",[])

    output=""
    for r in results:
        output+=f"Source:{r['url']}\n"
        output+=f"Content:{r['content']}\n\n"

    return output