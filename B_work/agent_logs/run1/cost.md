# RUN1 费用与用量记录

- **主模型**：`gemini-3.5-flash-lite`
- **计费方式**：Google AI Studio 官方 API（按量计费）
- **Token 用量统计（来自 `gemini-cli` `stream-json` 汇总事件）**：
  - 总 Tokens（含辅助路由）：`6,447,311`
  - 主模型 `gemini-3.5-flash-lite`：
    - 非缓存输入（`input`）：`1,131,494`
    - 命中缓存输入（`cached`）：`5,205,014`
    - 输出（`output_tokens`，含思考）：`7,365`
    - 小计：`6,408,832`
  - CLI 内部辅助模型 `gemini-3-flash-preview`（如主题摘要）：
    - 输入：`36,030` ｜ 输出：`514` ｜ 小计：`38,479`
- **理论单价估算（主模型）**：约 `$0.514`（按公开单价 Input `$0.3/M`、Cached `$0.03/M`、Output `$2.5/M`）
- **实际费用备注**：¥4.68（实测账单，含少量辅助路由 `gemini-3-flash-preview`）
