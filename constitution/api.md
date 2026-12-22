# API Constitution

> **草稿，待 Horizon 确认。** 本文是从 Horisation 现有代码（main `713ad6d`）归纳出来的
> 既有约定，不是新规定。确认前只作参考；与代码冲突时以代码为准，并把差异报出来。

## 1. 路径

- 一律 `/api/<领域>` 前缀，按领域挂 blueprint：`/api/auth`、`/api/market`、
  `/api/memos`、`/api/friends`、`/api/groups`、`/api/feedback`、`/api/polls`、
  `/api/farm` 等。
- 管理员专用的另开前缀，不混在普通领域里：`/api/admin/announcements`、
  `/api/admin/polls`、`/api/admin/activity`。
- 子资源用路径参数：`/api/auth/users/<username>/role`。领域内再细分时才加二级
  前缀（如 `/api/market/tasks`、`/api/market/fx`）。
- 路径里用用户名，不用内部自增 id；用户名同时是房间 key 和路由 key。

## 2. 请求

- 写操作用 JSON body，`request.get_json(silent=True)`，不是 dict 就返回
  `INVALID_JSON` 400。
- 读操作用 query 参数。
- 字符串参数先 `strip()` 再判空。

## 3. 响应外壳

每个响应都带 `ok`，成功和失败用同一层级的扁平结构，不额外包一层 `data`：

- 成功：`{"ok": true, ...业务字段}`，需要提示时加 `message`。
- 失败：`{"ok": false, "code": "<STABLE_CODE>", "error": "<English sentence>"}`。
- 创建成功返回 201；其余成功返回 200。

## 4. 错误码和错误文案

- `code` 是**稳定的大写下划线常量**，前端据此判断：`LOGIN_REQUIRED`、
  `INVALID_SESSION`、`ADMIN_REQUIRED`、`HORIZON_REQUIRED`、`INVALID_JSON`、
  `CREDENTIALS_REQUIRED`、`INVALID_CREDENTIALS`、`SUSPENDED`、`BLOCKED`、
  `CONTENT_BLOCKED`、`ANON_LIMIT_REACHED`、`LOGIN_FAILED`。
- `error` 是英文句子，**只给开发看**。前端不直接显示它：把 `code` 映射到 i18n
  key（例子：`frontend/src/lib/loginError.js`），没有 code 时才退回 HTTP 状态码。
- 状态码：400 参数错、401 未登录或凭据错、403 无权限或被封、404 不存在、
  410 接口已下线、422 内容被拦、429 超限、500 服务端异常。
- 带上限的错误补 `params`，例如 `{"max": 3}`，让文案能填数字。
- 500 的异常文本可能带表名和路径：记日志，不回给客户端。
- 不靠错误信息泄露存在性：账号不存在和密码错都返回 `INVALID_CREDENTIALS` 401。

## 5. 分页

- query 参数 `limit` + `offset`，服务端给默认值并夹紧上下界
  （例：`limit = min(200, max(1, int(args.get('limit', 100))))`）。
- 需要页码的旧接口用 `page`（从 1 起），新接口一律 `limit`/`offset`。
- 总数字段用 `total`，本页条数用 `count`，还有下一页用 `has_more`。

## 6. 时间

- 数据库存 **naive UTC**（`datetime.utcnow()`），不存本地时间。
- 返回给前端是 ISO 字符串；带 `Z` 后缀时表示 UTC（`isoformat() + 'Z'`），
  空值返回 `null`，不返回空字符串。
- 只有日期语义的字段（备忘的 `due_date`）保持 `YYYY-MM-DD`，时间用
  `HH:MM`（00:00–23:59）。
- 展示时区是 Chicago，转换在前端做；服务端不按本地时区存或比较。

## 7. 一个完整例子

`POST /api/auth/login`

请求：

```json
{ "username": "horizon", "password": "••••" }
```

成功 200：

```json
{
  "ok": true,
  "message": "Login successful",
  "user": { "username": "horizon", "display_name": "Horizon", "role": "admin" },
  "session_token": "••••"
}
```

失败 401：

```json
{ "ok": false, "code": "INVALID_CREDENTIALS", "error": "Invalid username or password" }
```

## 8. 改接口时

- 前后端一起动的改动，先在计划里定死接口契约（路径、方法、请求/响应 schema、
  错误码、一份示例 JSON），再进开发。
- 加或删一个接口，同步改 `CLAUDE.md` 的 *API Endpoints* 表。
- 已上线的 `code` 不要改名；要换就新增一个，旧的保留到前端不再依赖为止。
