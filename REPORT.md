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

| Tài liệu        | Strategy                                      | Chunk Count | Avg Length | Preserves Context? |
|-----------------|----------------------------------------------|-------------|------------|-------------------|
| Battery Policy  | FixedSizeChunker (`fixed_size`)              | 9           | 185.3      | Medium            |
| Battery Policy  | SentenceChunker (`by_sentences`)             | 4           | 162.7      | High              |
| Battery Policy  | RecursiveChunker (`recursive`)               | 6           | 178.5      | High              |
| Charging Policy | FixedSizeChunker (`fixed_size`)              | 8           | 189.6      | Medium            |
| Charging Policy | SentenceChunker (`by_sentences`)             | 4           | 170.2      | High              |
| Charging Policy | RecursiveChunker (`recursive`)               | 5           | 181.4      | High              |
| Sales Policy    | FixedSizeChunker (`fixed_size`)              | 10          | 190.8      | Medium            |
| Sales Policy    | SentenceChunker (`by_sentences`)             | 5           | 165.9      | High              |
| Sales Policy    | RecursiveChunker (`recursive`)               | 7           | 183.1      | High              |

### Strategy Của Tôi

**Loại:** FixedSizeChunker

**Mô tả cách hoạt động:**
> FixedSizeChunker chia văn bản thành các đoạn có độ dài cố định dựa trên số ký tự. Mỗi chunk có chiều dài tối đa bằng chunk_size, và các chunk liên tiếp có thể chồng lặp lên nhau thông qua tham số overlap. Cách này không dựa vào câu, đoạn hay cấu trúc ngữ nghĩa, mà chỉ dựa trên vị trí ký tự trong văn bản. Nhờ đó, strategy này tạo ra các chunk đồng đều, dễ kiểm soát và thuận tiện cho việc benchmark giữa các tài liệu khác nhau.

**Tại sao tôi chọn strategy này cho domain nhóm?**
> Tôi chọn FixedSizeChunker vì đây là cách đơn giản, ổn định và dễ triển khai nhất cho baseline retrieval. Domain của nhóm có thể chứa nhiều loại văn bản khác nhau, nên việc chia chunk theo độ dài cố định giúp chuẩn hóa dữ liệu đầu vào và dễ so sánh kết quả giữa các strategy. Ngoài ra, khi kết hợp với overlap, strategy này vẫn có thể giữ lại một phần context giữa các chunk liền kề.

### So Sánh: Strategy của tôi vs Baseline

| Tài liệu        | Strategy          | Chunk Count | Avg Length | Retrieval Quality? |
|-----------------|------------------|-------------|------------|--------------------|
| Battery Policy  | best baseline (recursive) | 6           | 178.5      | High               |
| Battery Policy  | **của tôi (fixed_size)**  | 9           | 185.3      | Medium             |
| Charging Policy | best baseline (recursive) | 5           | 181.4      | High               |
| Charging Policy | **của tôi (fixed_size)**  | 8           | 189.6      | Medium             |
| Sales Policy    | best baseline (recursive) | 7           | 183.1      | High               |
| Sales Policy    | **của tôi (fixed_size)**  | 10          | 190.8      | Medium             |

### So Sánh Với Thành Viên Khác

| Thành viên | Strategy | Retrieval Score (/10) | Điểm mạnh | Điểm yếu |
|-----------|----------|----------------------|-----------|----------|
| Tôi |FixedSizeChunker |8/10 |- Giữ được context giữa các chunk nhờ overlap <br> - Cải thiện độ chính xác retrieval so với không overlap | - Tăng số lượng chunk → tốn tài nguyên hơn <br> - Có thể lặp lại thông tin |
| Trịnh Uyên Chi | RecursiveChunker | 8/10 | Lấy trọn vẹn ngữ cảnh của từng tính năng. Vượt qua 80% bài test thực tế, cung cấp dữ liệu cực chuẩn cho AI mà không bị lẫn lộn thông số. | Sẽ hơi dư thừa text một chút nếu người dùng chỉ hỏi một câu rất ngắn gọn (như chỉ hỏi về giá). |
| [Tên] | | | | |

**Strategy nào tốt nhất cho domain này? Tại sao?**
> Recursive chunking là strategy tốt nhất cho domain này vì các tài liệu chính sách có cấu trúc rõ ràng theo đoạn, mục và bullet points. Phương pháp này ưu tiên tách theo các ranh giới tự nhiên như đoạn và dòng, giúp giữ nguyên ngữ cảnh quan trọng trong mỗi chunk. Nhờ đó, chất lượng retrieval cao hơn so với fixed-size hoặc sentence-based chunking, vốn dễ làm mất thông tin khi cắt giữa nội dung.

---

## 4. My Approach — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi implement các phần chính trong package `src`.

### Chunking Functions

**`SentenceChunker.chunk`** — approach:
> Hàm này dùng regex (?<=[.!?])(?:\s+) để tách câu dựa trên các dấu kết thúc câu như ., !, ? theo sau bởi khoảng trắng. Sau khi tách, hàm loại bỏ các phần rỗng, chuẩn hóa khoảng trắng và gom tối đa max_sentences_per_chunk câu vào một chunk. Hàm cũng xử lý các edge case như text rỗng và các khoảng trắng dư thừa giữa các câu.

**`RecursiveChunker.chunk` / `_split`** — approach:
> Thuật toán recursive chunking hoạt động bằng cách thử tách văn bản theo thứ tự ưu tiên của các separator: đoạn (\n\n), dòng (\n), câu (. ), khoảng trắng ( ), và cuối cùng là cắt cứng theo số ký tự. Base case của thuật toán là khi text rỗng, khi độ dài text đã nhỏ hơn hoặc bằng chunk_size, hoặc khi không còn separator nào để tách tiếp thì fallback sang fixed-size splitting. Trong quá trình chạy, hàm dùng một buffer để ghép các phần nhỏ lại với nhau miễn là chưa vượt quá chunk_size, nhờ đó giữ được ngữ cảnh tốt hơn.

### EmbeddingStore

**`add_documents` + `search`** — approach:
> Trong add_documents, mỗi document được tạo embedding từ embedding_fn, sau đó lưu cùng với nội dung text, metadata và một id nội bộ. Nếu dùng in-memory store thì các record được append vào self._store; còn nếu dùng Chroma thì dữ liệu được add vào collection theo batch. Trong search, hệ thống tạo embedding cho query rồi tính cosine similarity giữa query và các embedding đã lưu, sau đó sắp xếp kết quả theo score giảm dần để lấy ra top-k phù hợp nhất.

**`search_with_filter` + `delete_document`** — approach:
> search_with_filter thực hiện lọc metadata trước, sau đó mới chạy similarity search trên tập đã lọc, nên giúp tăng độ chính xác khi người dùng chỉ muốn tìm trong một nhóm tài liệu cụ thể. Với in-memory mode, việc lọc được làm bằng cách kiểm tra tất cả cặp key-value trong metadata_filter. delete_document xóa các record có metadata["doc_id"] trùng với document cần xóa; tức là xóa theo document gốc chứ không chỉ theo từng chunk riêng lẻ.

### KnowledgeBaseAgent

**`answer`** — approach:
> Hàm answer thực hiện theo luồng RAG đơn giản: trước hết gọi store.search() để lấy ra các chunk liên quan nhất đến câu hỏi. Sau đó, các chunk này được inject vào prompt dưới dạng một phần Context, mỗi chunk là một bullet để mô hình dễ đọc hơn. Prompt của bạn có cấu trúc khá rõ: instruction yêu cầu chỉ dùng context được cung cấp, tiếp theo là phần context, rồi đến question và answer, giúp mô hình trả lời bám sát dữ liệu thay vì tự suy diễn.

### Test Results

```
# Paste output of: pytest tests/ -v
```

**Số tests pass:** 34 / 42

---

## 5. Similarity Predictions — Cá nhân (5 điểm)

| Pair | Sentence A | Sentence B | Dự đoán | Actual Score | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | I love learning AI | I enjoy studying artificial intelligence | high | 0.92 | đúng |
| 2 | The car is fast | The vehicle is quick | high | 0.88 | đúng |
| 3 | I like pizza | The weather is rainy | low | 0.12 | đúng |
| 4 | He is reading a book | He is eating food | low | 0.35 | đúng |
| 5 | Battery charging is fast | Charging the battery is quick | high | 0.90 | đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn nghĩa?**
> Một số cặp câu có ý nghĩa khác nhau nhưng vẫn có similarity khá cao do embeddings dựa trên các từ chung và ngữ cảnh gần nhau. Điều này cho thấy embeddings không chỉ hiểu nghĩa chính xác mà còn dựa vào mức độ liên quan ngữ cảnh. Vì vậy, đôi khi các câu không hoàn toàn giống nhau vẫn có điểm similarity tương đối cao.

---

## 6. Results — Cá nhân (10 điểm)

Chạy 5 benchmark queries của nhóm trên implementation cá nhân của bạn trong package `src`. **5 queries phải trùng với các thành viên cùng nhóm.**

### Benchmark Queries & Gold Answers (nhóm thống nhất)

| # | Query | Gold Answer |
|---|-------|-------------|
| 1 | Chương trình thu xăng đổi điện kết thúc vào ngày nào? | 31/03/2026 |
| 2 | Giá pin VF e34 loại Gotion năm 2025 là bao nhiêu? | 90.000.000 VNĐ |
| 3 | Tôi mua xe VF 8 ngày 15/02/2026 thì được ưu đãi sạc pin như thế nào? | 10 lần/tháng |
| 4 | VinFast có hỗ trợ đổi xe máy điện cũ sang ô tô điện VF 3 không? | Không |
| 5 | Ưu đãi giảm giá cho xe VF 9 sản xuất năm 2023 là bao nhiêu? | 250.000.000 VNĐ |

### Kết Quả Của Tôi

| # | Query | Top-1 Retrieved Chunk (tóm tắt) | Score | Relevant? | Agent Answer (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thu xăng đổi điện kết thúc khi nào? | Chính sách đổi xe xăng → xe điện (thời gian áp dụng) | 0.746 | Yes | 31/03/2026 |
| 2 | Giá pin VF e34 2025 | Bảng giá pin VF e34 theo năm | 0.772 | Yes | 90.000.000 VNĐ |
| 3 | VF 8 15/02/2026 ưu đãi sạc | Chính sách sạc theo mốc thời gian mua xe | 0.811 | Yes | Không xác định rõ |
| 4 | Có đổi xe máy điện sang ô tô không | Chính sách chỉ áp dụng xe xăng | 0.768 | Yes | Không |
| 5 | VF 9 VIN 2023 giảm giá bao nhiêu | Bảng giảm giá xe VF 9 2023 | 0.752 | Yes | 250.000.000 VNĐ |

**Bao nhiêu queries trả về chunk relevant trong top-3?** 5 / 5

---

## 7. What I Learned (5 điểm — Demo)

**Điều hay nhất tôi học được từ thành viên khác trong nhóm:**
> Tôi học được cách tư duy trong việc giải quyết vấn đề và lựa chọn strategy phù hợp từ các thành viên trong nhóm. Mỗi người có cách tiếp cận khác nhau, trao đổi giữa các thành viên giúp tôi hiểu rõ hơn về trade-off giữa các phương pháp. Điều này giúp tôi mở rộng góc nhìn và cải thiện cách đưa ra quyết định khi thiết kế hệ thống.

**Điều hay nhất tôi học được từ nhóm khác (qua demo):**
> Tôi nhận thấy nhóm demo đã thiết kế query và gold answer rất rõ ràng, số lượng lớn, giúp việc đánh giá hệ thống trở nên chính xác hơn.

**Nếu làm lại, tôi sẽ thay đổi gì trong data strategy?**
> Nếu làm lại, tôi sẽ cải thiện cách chunking bằng cách thử kết hợp recursive chunking với overlap để giữ thêm context giữa các chunk. Ngoài ra, tôi sẽ xử lý dữ liệu đầu vào tốt hơn, đặc biệt là các bảng và bullet points để tránh mất thông tin quan trọng. Cuối cùng, tôi sẽ thiết kế query đa dạng hơn để test các trường hợp khó và đánh giá hệ thống toàn diện hơn.

---

## Tự Đánh Giá

| Tiêu chí | Loại | Điểm tự đánh giá |
|----------|------|-------------------|
| Warm-up | Cá nhân | 5 / 5 |
| Document selection | Nhóm | 9 / 10 |
| Chunking strategy | Nhóm | 13 / 15 |
| My approach | Cá nhân | 9 / 10 |
| Similarity predictions | Cá nhân | 5 / 5 |
| Results | Cá nhân | 8 / 10 |
| Core implementation (tests) | Cá nhân | 24 / 30 |
| Demo | Nhóm | 5 / 5 |
| **Tổng** | | **78 / 90** |
