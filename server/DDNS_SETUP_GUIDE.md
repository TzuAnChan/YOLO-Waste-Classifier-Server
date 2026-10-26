# 🌐 YOLO Server DDNS 外網訪問設置指南

## 📋 概述
本指南將幫助您設置 DDNS (動態域名系統)，讓手機APP能通過固定域名訪問您的 YOLO 垃圾分類服務器。

---

## 🎯 最終目標
- **服務器**: 運行在動態IP上的 YOLO API
- **手機APP**: 通過 `http://yourname.ddns.net:8337` 上傳圖片
- **功能**: 垃圾分類識別 (鋁罐、紙餐盒、一般垃圾)

---

## 📝 Step 1: DDNS 服務註冊

### 方案 A: No-IP (推薦)
1. 訪問 [No-IP.com](https://www.noip.com/)
2. 註冊免費帳號
3. 創建主機名，如: `yourproject.ddns.net`
4. 記錄您的域名和帳號資訊

### 方案 B: DuckDNS (簡單)
1. 訪問 [DuckDNS.org](https://www.duckdns.org/)
2. 使用 GitHub 帳號登入
3. 創建域名，如: `yourproject.duckdns.org`
4. 複製您的 token

---

## 🔧 Step 2: DDNS 客戶端設置

### Windows 系統
```bash
# No-IP 客戶端
1. 下載 No-IP DUC (Dynamic Update Client)
2. 安裝並登入您的帳號
3. 選擇要更新的主機名
4. 啟用自動更新

# DuckDNS 客戶端
1. 下載 DuckDNS Windows 客戶端
2. 配置您的域名和 token
3. 設置為開機啟動
```

### 路由器設置 (推薦)
```bash
1. 登入路由器管理介面
2. 找到 "DDNS" 或 "動態DNS" 設置
3. 選擇服務提供商 (No-IP/DuckDNS)
4. 輸入帳號資訊和域名
5. 啟用 DDNS 服務
```

---

## 🌐 Step 3: 網路配置

### 端口轉發設置
```bash
1. 登入路由器管理介面
2. 找到 "端口轉發" 或 "Port Forwarding"
3. 添加新規則:
   - 外部端口: 8337
   - 內部IP: 192.168.x.x (您的電腦IP)
   - 內部端口: 8337
   - 協議: TCP
4. 保存設置
```

### 防火牆設置
```bash
# Windows 防火牆
1. 打開 Windows Defender 防火牆
2. 選擇 "允許應用通過防火牆"
3. 添加 Python 或允許端口 8337

# 路由器防火牆
確保路由器防火牆不阻擋端口 8337
```

---

## 🚀 Step 4: 服務器啟動

### 4.1 確認配置
檢查 `.env` 文件配置:
```bash
HOST=0.0.0.0                    # 接受外網連接
PORT=8337                       # 隱密端口
DEBUG=false                     # 生產模式
CORS_ORIGINS=*                  # 允許跨域
ENABLE_API_AUTH=false           # 簡化認證
LOG_LEVEL=INFO                  # 記錄訪問日誌
```

### 4.2 安裝依賴
```bash
pip install -r requirements.txt
```

### 4.3 啟動服務器
```bash
# 方式 1: 使用啟動腳本 (推薦)
python start_server.py

# 方式 2: 直接使用 uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8337
```

---

## 🧪 Step 5: 測試驗證

### 5.1 本地測試
```bash
# 健康檢查
curl http://localhost:8337/health

# 使用測試腳本
python test_api.py http://localhost:8337
```

### 5.2 外網測試
```bash
# 健康檢查
curl http://yourname.ddns.net:8337/health

# 完整測試
python test_api.py http://yourname.ddns.net:8337 test_image.jpg
```

### 5.3 手機APP連接
```javascript
// 在您的APP中使用
const API_BASE_URL = "http://yourname.ddns.net:8337";

// 上傳圖片分類
fetch(`${API_BASE_URL}/classify`, {
  method: 'POST',
  body: formData,
  headers: {
    'Content-Type': 'multipart/form-data',
  },
});
```

---

## 🔒 安全注意事項

### 基本防護
- ✅ 使用隱密端口 (8337)
- ✅ 文件大小限制 (5MB)
- ✅ 文件類型檢查
- ✅ 請求日誌記錄
- ✅ 錯誤處理

### 可選增強
```bash
# 如果需要更高安全性
ENABLE_API_AUTH=true             # 啟用API認證
API_KEY=your-secret-key          # 設置API密鑰
CORS_ORIGINS=https://yourapp.com # 限制域名
```

---

## 🐛 常見問題排除

### Q1: 無法從外網訪問
```bash
解決方案:
1. 檢查路由器端口轉發設置
2. 確認DDNS域名解析正確
3. 測試路由器外網IP是否可達
4. 檢查ISP是否封鎖端口
```

### Q2: DDNS域名無法解析
```bash
解決方案:
1. 確認DDNS客戶端正常運行
2. 檢查域名服務商設置
3. 等待DNS傳播 (最多24小時)
4. 使用nslookup測試域名解析
```

### Q3: 服務器啟動失敗
```bash
解決方案:
1. 檢查模型文件是否存在
2. 確認端口8337未被占用
3. 驗證Python依賴完整安裝
4. 查看啟動日誌錯誤信息
```

### Q4: 分類請求失敗
```bash
解決方案:
1. 檢查圖片格式 (支持JPEG/PNG)
2. 確認文件大小小於5MB
3. 驗證模型載入成功
4. 查看服務器錯誤日誌
```

---

## 📞 支援資源

### 測試工具
- `python test_api.py` - API功能測試
- `curl` - 簡單HTTP測試
- 瀏覽器 - 查看API文檔 (`/docs`)

### 監控日誌
```bash
# 查看實時日誌
tail -f logs/access.log  # 如果有日誌文件
python start_server.py   # 控制台輸出
```

### 性能監控
- 健康檢查: `/health`
- API文檔: `/docs`
- 標籤列表: `/labels`

---

## 🎉 完成！

設置完成後，您的手機APP就可以通過固定域名 `http://yourname.ddns.net:8337/classify` 上傳圖片進行垃圾分類識別了！

記得在測試完成後關閉服務器，或設置適當的安全措施。