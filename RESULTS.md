# 實測結果（2026-12-28 14:04–14:32 Asia/Taipei，Claude Pro）

- 任務：每路跑 PBKDF2 1.3 億次迭代（雲端約 17–23 秒 CPU）、寫 `results/lane-NN.txt`、commit 推 branch。
- 測法：`claude --cloud --model haiku --effort low`，一句指令；30 路以 10 路一波平行建立。
- 單路基準：31 秒（lane 00）；事後單獨開的 lane 31 為 26 秒。
- 30 路：**30/30 建立成功（78 秒開完），前 10 路約 57 秒全完成，其餘 20 路觀察 25 分鐘以上無 branch**，疑似卡在排隊/provisioning。
- 效率：10 路平行 57 秒做完 10 件 vs 依序約 300 秒，快約 5 倍；30 路一次全開反而卡住——分批開＋監控重試才是正確用法。
