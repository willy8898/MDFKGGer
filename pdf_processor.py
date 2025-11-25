import fitz  # PyMuPDF
import json
import os
from openai import OpenAI

# https://gemini.google.com/share/60b21ad54eb9
# 強迫 LLM 把 PDF 裡的自然語言（例如：「請把 DB timeout 加大到 30s」）轉換成電腦可讀的 JSON。
class UpgradeDocAnalyzer:
    def __init__(self, base_url, api_key, model_name):
        self.client = OpenAI(base_url=base_url, api_key=api_key)
        self.model = model_name

    def extract_text_from_pdf(self, pdf_path):
        """讀取 PDF 所有頁面的純文字"""
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        return text

    def analyze_requirements(self, pdf_text):
        """
        核心邏輯：將雜亂的文件文字轉換為結構化的 JSON 指令集
        """
        system_prompt = (
            "你是一位資深的軟體架構師。你的任務是閱讀開發文件(Upgrade Guide)，"
            "並提取出所有需要修改的 Configuration 資訊。\n"
            "請嚴格遵守以下規則：\n"
            "1. 輸出格式必須是標準的 JSON Array，不要包含 Markdown 標記。\n"
            "2. 每個項目的結構如下：\n"
            "   {\n"
            "     'service_version': '版號',\n"
            "     'target_filename': '猜測或指定的設定檔名稱 (例如 application.yaml)',\n"
            "     'action_type': 'ADD' | 'MODIFY' | 'DELETE',\n"
            "     'config_key': '參數名稱 (例如 spring.datasource.url)',\n"
            "     'new_value': '新的值 (如果是刪除則留空)',\n"
            "     'reason': '修改原因或備註'\n"
            "   }\n"
            "3. 如果文件中有多個服務或多個檔案，請全部列出。"
        )

        user_prompt = f"以下是開發文件內容：\n\n{pdf_text}"

        print("🔍 正在分析 PDF 文件需求，這可能需要幾秒鐘...")
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1, # 需要精確的 Extraction
            response_format={"type": "json_object"} # 如果你的 API 支援 JSON Mode 最好開啟
        )

        try:
            content = response.choices[0].message.content
            # 清理可能的 Markdown
            if content.startswith("```json"):
                content = content.split("\n", 1)[1].rsplit("\n", 1)[0]
            
            # 嘗試解析 JSON
            # 注意：如果 LLM 回傳的是一個 list，外層可能需要包一個 dict 或直接 eval (不建議)
            # 這裡假設 LLM 會回傳 {"changes": [...]} 或是直接 List
            data = json.loads(content)
            
            # 容錯處理：有些模型會回傳 {"items": [...]}
            if isinstance(data, dict):
                for key in data:
                    if isinstance(data[key], list):
                        return data[key]
                return [] # 格式不符
            elif isinstance(data, list):
                return data
                
        except json.JSONDecodeError:
            print("❌ LLM 回傳的不是有效的 JSON，請檢查 Prompt 或 Log。")
            print("Raw output:", content)
            return []
        
        return []

# --- 整合測試 ---
if __name__ == "__main__":
    # 填入你的 API 資訊
    API_BASE = "[https://your-company-internal-api.com/v1](https://your-company-internal-api.com/v1)"
    API_KEY = "sk-xxxxxxxx"
    MODEL_NAME = "gpt-4o"

    analyzer = UpgradeDocAnalyzer(API_BASE, API_KEY, MODEL_NAME)
    
    # 假設你有一個文件叫 upgrade_v2.pdf
    pdf_path = "upgrade_v2.pdf"
    
    # 如果沒有 PDF，我們先用假文字模擬測試
    if not os.path.exists(pdf_path):
        print("找不到 PDF，使用模擬文字測試...")
        simulated_text = """
        Service Upgrade Document v2.1
        -----------------------------
        1. Update `application.yaml`:
           - Change `server.port` to 8080
           - Add new parameter `feature.toggle.new-ui` = true
        2. In `db.properties`:
           - Remove `old.db.password`
        """
        change_plan = analyzer.analyze_requirements(simulated_text)
    else:
        text = analyzer.extract_text_from_pdf(pdf_path)
        change_plan = analyzer.analyze_requirements(text)

    # 顯示提取出的計畫
    print(json.dumps(change_plan, indent=2, ensure_ascii=False))