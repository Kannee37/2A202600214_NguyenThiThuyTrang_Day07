# Báo Cáo Lab 7: Embedding & Vector Store

**Họ tên:** Nguyễn Thị Thùy Trang
**Nhóm:** C401-B4
**Ngày:** 10/04/2026

---

## 1. Warm-up (5 điểm)

### Cosine Similarity (Ex 1.1)

**High cosine similarity nghĩa là gì?**
> Hai vector có cosine similarity cao nghĩa là chúng có hướng gần giống nhau, tức là nội dung/ngữ nghĩa của hai câu tương đồng.

**Ví dụ HIGH similarity:**
- Sentence A: I love learning artificial intelligence.
- Sentence B: I enjoy studying AI and machine learning.
- Tại sao tương đồng: Cả hai đều nói về việc thích học AI, chỉ khác cách diễn đạt.

**Ví dụ LOW similarity:**
- Sentence A: I love learning artificial intelligence.
- Sentence B: The weather is very cold today.
- Tại sao khác: Hai câu nói về hai chủ đề hoàn toàn khác nhau (AI vs thời tiết).

**Tại sao cosine similarity được ưu tiên hơn Euclidean distance cho text embeddings?**
> Cosine similarity đo độ tương đồng về hướng (semantic), không bị ảnh hưởng bởi độ dài vector, trong khi Euclidean distance phụ thuộc vào độ lớn nên kém phù hợp với embeddings.

### Chunking Math (Ex 1.2)

**Document 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> Bước 1: Tính step: step = chunk_size - overlap = 500 - 50 = 450
> Bước 2: Tính số chunks: chunks ≈ ceil(10000 / 450) = ceil(22.22) = 23
> *Đáp án:* 23 chunks

**Nếu overlap tăng lên 100, chunk count thay đổi thế nào? Tại sao muốn overlap nhiều hơn?**
> step = 500 - 100 = 400
> chunks ≈ ceil(10000 / 400) = ceil(25) = 25
> Số chunk tăng lên (từ 23 → 25) vì bước nhảy nhỏ hơn. Overlap lớn hơn giúp giữ lại nhiều context giữa các chunk, từ đó cải thiện độ chính xác của retrieval.

---

## 2. Document Selection — Nhóm (10 điểm)

### Domain & Lý Do Chọn
**Domain:** Xe điện VinFast

**Tại sao nhóm chọn domain này?**
Nhóm chọn domain này vì vừa hoàn thành cuộc thi Hackathon về trợ lý ảo AI Vivi. Việc áp dụng RAG sẽ giúp giải quyết triệt để vấn đề thông tin sai lệch về thông số kỹ thuật và chính sách pin, vốn là những nội dung đòi hỏi độ chính xác tuyệt đối.

### Data Inventory

| # | Tên tài liệu | Nguồn | Số ký tự | Metadata đã gán |
|---|--------------|-------|----------|-----------------|
| 1 | battery_0326 | https://vinfastauto.com/vn_vi/hop-dong-va-chinh-sach | 2839 | {"doc_code": "POL_BATT_0326", "effective_date": "2026-03-01", "policy_type": "battery", "model": "All EVs", "is_active": true} |
| 2 | charging_ev_0326 | https://vinfastauto.com/vn_vi/hop-dong-va-chinh-sach | 2944 | {"doc_code": "POL_CHAR_0326", "effective_date": "2026-03-01", "policy_type": "charging", "model": "All EVs", "is_active": true} |
| 3 | discontinued_models_0326 | https://vinfastauto.com/vn_vi/hop-dong-va-chinh-sach | 3451 | {"doc_code": "POL_DISC_0326", "effective_date": "2026-03-01", "policy_type": "support", "model": "Fadil, Lux", "is_active": true} |
| 4 | gas_to_ev_0326 | https://vinfastauto.com/vn_vi/hop-dong-va-chinh-sach | 1923 | {"doc_code": "PROMO_GAS2EV_0326", "effective_date": "2026-03-01", "policy_type": "promotion", "model": "All EVs", "is_active": true} |
| 5 | sales_0326 | https://vinfastauto.com/vn_vi/hop-dong-va-chinh-sach | 5923 | {"doc_code": "REP_SALES_0326", "effective_date": "2026-03-01", "policy_type": "sales", "model": "All", "is_active": false} |
| 6 | sales_0426 | https://vinfastauto.com/vn_vi/hop-dong-va-chinh-sach | 5895 | {"doc_code": "REP_SALES_0426", "effective_date": "2026-04-01", "policy_type": "sales", "model": "All", "is_active": true} |

### Metadata Schema

| Trường metadata | Kiểu | Ví dụ giá trị | Tại sao hữu ích cho retrieval? |
|----------------|------|---------------|-------------------------------|
| doc_code | string | POL_BATT_0326 | Định danh để tránh lẫn lộn |
| effective_date | date | 2026-02-12 | Ưu tiên các chính sách, quyết định mới |
| policy_type | string | sales | Lọc các chính sách theo loại |
| model | string | VF3 | Filter |
| is_active | boolean | true | Đánh dấu chính sách còn hiệu lực |
---

## 3. Chunking Strategy — Cá nhân chọn, nhóm so sánh (15 điểm)

### Baseline Analysis

Chạy `ChunkingStrategyComparator().compare()` trên 2-3 tài liệu:

| Tài liệu | Strategy | Chunk Count | Avg Length | Preserves Context? |
|-----------|----------|-------------|------------|-------------------|
| | FixedSizeChunker (`fixed_size`) | | | |
| | SentenceChunker (`by_sentences`) | | | |
| | RecursiveChunker (`recursive`) | | | |

### Strategy Của Tôi

**Loại:** FixedSizeChunker

**Mô tả cách hoạt động:**
> FixedSizeChunker chia văn bản thành các đoạn có độ dài cố định dựa trên số ký tự. Mỗi chunk có chiều dài tối đa bằng chunk_size, và các chunk liên tiếp có thể chồng lặp lên nhau thông qua tham số overlap. Cách này không dựa vào câu, đoạn hay cấu trúc ngữ nghĩa, mà chỉ dựa trên vị trí ký tự trong văn bản. Nhờ đó, strategy này tạo ra các chunk đồng đều, dễ kiểm soát và thuận tiện cho việc benchmark giữa các tài liệu khác nhau.

**Tại sao tôi chọn strategy này cho domain nhóm?**
> Tôi chọn FixedSizeChunker vì đây là cách đơn giản, ổn định và dễ triển khai nhất cho baseline retrieval. Domain của nhóm có thể chứa nhiều loại văn bản khác nhau, nên việc chia chunk theo độ dài cố định giúp chuẩn hóa dữ liệu đầu vào và dễ so sánh kết quả giữa các strategy. Ngoài ra, khi kết hợp với overlap, strategy này vẫn có thể giữ lại một phần context giữa các chunk liền kề.

**Code snippet (nếu custom):**
```python
# Paste implementation here
```

### So Sánh: Strategy của tôi vs Baseline

| Tài liệu | Strategy | Chunk Count | Avg Length | Retrieval Quality? |
|-----------|----------|-------------|------------|--------------------|
| | best baseline | | | |
| | **của tôi** | | | |

### So Sánh Với Thành Viên Khác

| Thành viên | Strategy | Retrieval Score (/10) | Điểm mạnh | Điểm yếu |
|-----------|----------|----------------------|-----------|----------|
| Tôi |FixedSizeChunker |8/10 |- Giữ được context giữa các chunk nhờ overlap <br> - Cải thiện độ chính xác retrieval so với không overlap | - Tăng số lượng chunk → tốn tài nguyên hơn <br> - Có thể lặp lại thông tin |
| Trịnh Uyên Chi | RecursiveChunker | 8/10 | Lấy trọn vẹn ngữ cảnh của từng tính năng. Vượt qua 80% bài test thực tế, cung cấp dữ liệu cực chuẩn cho AI mà không bị lẫn lộn thông số. | Sẽ hơi dư thừa text một chút nếu người dùng chỉ hỏi một câu rất ngắn gọn (như chỉ hỏi về giá). |
| [Tên] | | | | |

**Strategy nào tốt nhất cho domain này? Tại sao?**
> *Viết 2-3 câu:*

---

## 4. My Approach — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi implement các phần chính trong package `src`.

### Chunking Functions

**`SentenceChunker.chunk`** — approach:
> *Viết 2-3 câu: dùng regex gì để detect sentence? Xử lý edge case nào?*

**`RecursiveChunker.chunk` / `_split`** — approach:
> *Viết 2-3 câu: algorithm hoạt động thế nào? Base case là gì?*

### EmbeddingStore

**`add_documents` + `search`** — approach:
> *Viết 2-3 câu: lưu trữ thế nào? Tính similarity ra sao?*

**`search_with_filter` + `delete_document`** — approach:
> *Viết 2-3 câu: filter trước hay sau? Delete bằng cách nào?*

### KnowledgeBaseAgent

**`answer`** — approach:
> *Viết 2-3 câu: prompt structure? Cách inject context?*

### Test Results

```
# Paste output of: pytest tests/ -v
```

**Số tests pass:** __ / __

---

## 5. Similarity Predictions — Cá nhân (5 điểm)

| Pair | Sentence A | Sentence B | Dự đoán | Actual Score | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | | | high / low | | |
| 2 | | | high / low | | |
| 3 | | | high / low | | |
| 4 | | | high / low | | |
| 5 | | | high / low | | |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn nghĩa?**
> *Viết 2-3 câu:*

---

## 6. Results — Cá nhân (10 điểm)

Chạy 5 benchmark queries của nhóm trên implementation cá nhân của bạn trong package `src`. **5 queries phải trùng với các thành viên cùng nhóm.**

### Benchmark Queries & Gold Answers (nhóm thống nhất)

| # | Query | Gold Answer |
|---|-------|-------------|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
| 5 | | |

### Kết Quả Của Tôi

| # | Query | Top-1 Retrieved Chunk (tóm tắt) | Score | Relevant? | Agent Answer (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |

**Bao nhiêu queries trả về chunk relevant trong top-3?** __ / 5

---

## 7. What I Learned (5 điểm — Demo)

**Điều hay nhất tôi học được từ thành viên khác trong nhóm:**
> *Viết 2-3 câu:*

**Điều hay nhất tôi học được từ nhóm khác (qua demo):**
> *Viết 2-3 câu:*

**Nếu làm lại, tôi sẽ thay đổi gì trong data strategy?**
> *Viết 2-3 câu:*

---

## Tự Đánh Giá

| Tiêu chí | Loại | Điểm tự đánh giá |
|----------|------|-------------------|
| Warm-up | Cá nhân | / 5 |
| Document selection | Nhóm | / 10 |
| Chunking strategy | Nhóm | / 15 |
| My approach | Cá nhân | / 10 |
| Similarity predictions | Cá nhân | / 5 |
| Results | Cá nhân | / 10 |
| Core implementation (tests) | Cá nhân | / 30 |
| Demo | Nhóm | / 5 |
| **Tổng** | | **/ 100** |
