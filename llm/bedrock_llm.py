from langchain_aws import ChatBedrock

def get_llm():
    return ChatBedrock(
        model_id="us.meta.llama3-2-1b-instruct-v1:0",  
        region_name="us-east-1",
        model_kwargs={
            "temperature": 0.3,
            "max_gen_len": 512,
            "top_p": 0.9
        }
    )