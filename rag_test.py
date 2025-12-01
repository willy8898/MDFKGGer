import re
import requests
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# --- 設定模型 ---
# 溫度設低一點 (0.1)，讓提取的資訊更精準，不要隨意創造
llm = ChatOllama(model="qwen2.5-coder:latest", temperature=0.1)

# --- 模擬：外部 PBI 讀取器 (針對你的第 1 點) ---
def fetch_azure_pbi_content(url):
    """
    真實場景：這裡使用 requests + Azure PAT (Personal Access Token) 呼叫 Azure API。
    這裡我們用 Mock 資料模擬抓取到的 PBI 內容。
    API 文件參考: https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-items/get
    """
    print(f"正在抓取外部連結內容: {url} ...")
    
    # 假設這是透過 API 從 Azure DevOps 抓回來的 JSON description
    if "12345" in url:
        return """
        [Azure PBI #12345] 詳細內容:
        需求描述: 需要將 Payment Service 的逾時時間延長，並新增重試機制。
        變更原因: 上週發生兩次資料庫連線瞬斷導致交易失敗。
        """
    return "無法讀取該 PBI 內容。"

# --- 主程式：文件前處理與 RAG ---
def analyze_deployment_doc(local_doc_content):
    
    # 1. 預處理：掃描連結並抓取內容 (Hydration)
    # 尋找類似 azure.com/.../workitems/12345 的連結
    urls = re.findall(r'(https?://[^\s]+)', local_doc_content)
    external_context = ""
    
    for url in urls:
        if "azure" in url or "workitems" in url: # 簡單過濾
            pbi_content = fetch_azure_pbi_content(url)
            external_context += f"\n--- 外部連結內容 ({url}) ---\n{pbi_content}\n"

    # 2. 組合最終 Context
    full_context = f"""
    【本地開發文件內容】:
    {local_doc_content}
    
    【關聯的外部系統/PBI 內容】:
    {external_context}
    """

    # 3. 設計 Prompt (針對你的 4 點需求)
    # Qwen-coder 對 Markdown 和結構化指令理解很好
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", "你是一位資深的 SRE/DevOps 工程師。請根據提供的開發文件與外部 PBI 資訊，協助我進行部署前的分析。"),
        ("user", """
        請仔細閱讀以下內容，並歸納出以下四個重點。請使用 Markdown 格式輸出。

        Context:
        {context}

        請依序回答：
        1. **開發目的與 PBI 摘要**: 
           - 說明這次變更是為了解決什麼問題或新增什麼功能？
           - 摘要外部 PBI 的重點內容。
        
        2. **修改的 Service 與 Config**: 
           - 列出所有被修改的 Service 名稱。
           - 明確指出對應的版本號 (Version)。
           - 列出具體的 Config Key 和修改後的 Value (若是 Secret 請標註)。

        3. **部署順序與相依性**: 
           - 這些 Service 之間是否有啟動順序的相依性？(例如 A 必須先於 B)。
           - 如果有，請列出具體的部署步驟 1, 2, 3...。
           - 如果沒有，請註明「無特定順序」。

        4. **驗證與檢查手法**: 
           - 對應第 3 點的順序，列出每個步驟部署後該如何檢查？
           - 若文件有提到特定的 API 測試、Log 關鍵字或 Health Check URL，請務必列出。
        """)
    ])

    # 4. 執行 Chain
    chain = prompt_template | llm | StrOutputParser()
    response = chain.invoke({"context": full_context})
    
    return response

# --- 測試資料 (模擬你的本地 Markdown 文件) ---
mock_local_file = """
# Release Note v1.2

本次更新關聯單號: https://dev.azure.com/myorg/project/_workitems/edit/12345

## 修改內容
我們修改了 `payment-service` 和 `order-service`。
`payment-service` 升級到 v2.1.0，主要是為了修正 DB timeout 問題。
`order-service` 升級到 v1.5.4，配合 payment 的重試邏輯。

## Config 變更
### payment-service
- `db.timeout`: 改為 `30s` (原為 10s)
- `retry.count`: 新增 key，值為 `3`

### order-service
- `payment.endpoint`: 不變
- `feature.async_process`: `true`

## 部署注意事項
**注意！** 必須先部署 `payment-service`，確認 DB 連線正常後，才能部署 `order-service`，否則訂單會掉單。

## 檢查方式
1. Payment: `curl localhost:8080/health` 應回傳 200。檢查 log 是否有 "DB connection established"。
2. Order: 呼叫 `POST /api/create-order` 測試一筆假單。
"""

# 執行
if __name__ == "__main__":
    result = analyze_deployment_doc(mock_local_file)
    print(result)