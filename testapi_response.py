from langchain_openai import ChatOpenAI

# 設定您的內部 LLM
llm = ChatOpenAI(
    openai_api_key="您的_INTERNAL_API_KEY",      # 公司給的 Key
    openai_api_base="您的_BASE_URL",             # 公司給的 URL (例如 http://internal-llm/v1)
    model_name="您的_MODEL_ID",                  # 公司給的 Model ID
    temperature=0                                # 維運工作建議設為 0，確保輸出穩定
)

# 測試一下
response = llm.invoke("你好，請幫我寫一個修改 YAML 檔案的 Python 腳本")
print(response.content)