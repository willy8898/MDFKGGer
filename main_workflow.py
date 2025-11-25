# main_workflow.py
import os
# 引入我們寫好的兩個 class
from config_agent import ConfigAgent 
from pdf_processor import UpgradeDocAnalyzer

def main():
    # 設定
    API_BASE = "..."
    API_KEY = "..."
    MODEL_NAME = "gpt-4o"
    PDF_PATH = "release_note_v1.2.pdf"
    PROJECT_ROOT = "./my-service-repo" # 你的專案程式碼路徑

    # 1. 初始化
    analyzer = UpgradeDocAnalyzer(API_BASE, API_KEY, MODEL_NAME)
    agent = ConfigAgent(API_BASE, API_KEY, MODEL_NAME)

    # 2. 讀取並分析 PDF
    if os.path.exists(PDF_PATH):
        raw_text = analyzer.extract_text_from_pdf(PDF_PATH)
    else:
        print("❌ 找不到 PDF 檔案")
        return

    # 3. 獲取變更計畫
    change_plan = analyzer.analyze_requirements(raw_text)
    
    if not change_plan:
        print("沒有偵測到任何變更需求。")
        return

    print("\n📋 === 預計執行變更計畫 (Plan) ===")
    for idx, item in enumerate(change_plan):
        print(f"{idx+1}. [{item['action_type']}] 檔案: {item['target_filename']}")
        print(f"   Key: {item['config_key']} -> Value: {item['new_value']}")
        print(f"   原因: {item['reason']}")
    
    # 4. 安全確認
    if input("\n是否繼續執行上述變更？(y/n): ").lower() != 'y':
        print("已取消。")
        return

    # 5. 執行變更
    for item in change_plan:
        # 組合出實際檔案路徑
        # 注意：PDF 裡通常只寫 "application.yaml"，你需要把它對應到 "src/main/resources/application.yaml"
        # 這裡做一個簡單的遞迴搜尋
        target_file = item['target_filename']
        full_path = None
        
        for root, dirs, files in os.walk(PROJECT_ROOT):
            if target_file in files:
                full_path = os.path.join(root, target_file)
                break
        
        if not full_path:
            print(f"⚠️  跳過：在專案目錄中找不到檔案 {target_file}")
            continue

        # 組合指令給 ConfigAgent
        instruction = (
            f"Action: {item['action_type']}\n"
            f"Key: {item['config_key']}\n"
            f"Value: {item['new_value']}\n"
            f"Reason: {item['reason']}"
        )
        
        print(f"\n🚀 正在處理: {target_file} ...")
        agent.process_modification(full_path, instruction)

if __name__ == "__main__":
    main()