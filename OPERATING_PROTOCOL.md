# F1.5 — Quy ước vận hành bổ sung

Ngày áp dụng: 23/12/2026 (UTC+7).
Đọc cùng MASTER.md. Giữ nguyên phiên bản F1.5, 30 tiêu chí, 12 bước, trọng số và hồ sơ lịch sử. Không sửa hồi tố. Quy ước này bổ sung cách vận hành, không phải bằng chứng engine tự động đã hoàn thiện.

## 1. Quản lý cuộc trò chuyện và checkpoint

- Người dùng mong muốn cảnh báo khi cuộc trò chuyện gần 90% giới hạn. ChatGPT không có chỉ số dung lượng chính xác trong phiên này; không báo phần trăm giả hoặc hứa cảnh báo đúng 90%. Chủ động cảnh báo nếu nhận thấy nguy cơ mất ngữ cảnh, và ưu tiên bàn giao sớm.
- Sau mỗi batch, lưu hồ sơ dự báo và hậu kiểm riêng lên repository khi có quyền ghi; chỉ công nhận đã lưu khi thao tác thành công. Không ghi đè hồ sơ chốt cũ.
- Đề xuất checkpoint sau mỗi 5 batch hoặc 25 trận mới (điều kiện nào đến trước), ghi ngày, phiên bản, số batch, mã đã chốt/chờ, tình trạng kiểm toán, nguồn dữ liệu, lỗi, tiến độ 100 trận và cấu hình. Không đợi đầy chat. Không cộng trùng trận.
- Lệnh [xuất dữ liệu]: tạo bộ bàn giao từ MASTER, quy ước bổ sung, dữ liệu và lịch sử thực sự truy xuất được; ghi rõ phần thiếu, số liệu tạm tính, danh mục file và mã kiểm tra tính toàn vẹn. Không xuất thông tin xác thực, raw Odds API hay dữ liệu B1.4. Không gọi bộ phục dựng là đầy đủ nếu thiếu lịch sử. Chat mới đọc MASTER.md, OPERATING_PROTOCOL.md, các checkpoint và updates mới nhất từ repo.

## 2. Lệnh [phân tích] — chủ động tìm trận và dữ liệu

- Chỉ chạy khi người dùng gửi lệnh trong chat, không chạy nền/định kỳ hoặc tự đặt cược. Mốc bắt đầu là giờ hiện tại tại Việt Nam (UTC+7); hiểu 2 tiếng gần nhất là các trận chưa bắt đầu có kickoff trong 120 phút tiếp theo. Không đưa trận đã bóng lăn vào dự báo pre-match.
- Phạm vi: Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Süper Lig, Eredivisie, Primeira Liga. Ba giải mới là nhóm thử nghiệm như MASTER.
- Rà lịch hiện hành; xác minh trận, kickoff, giải và đội hình XI chính thức hai đội từ nguồn tin cậy. Trận chưa có XI chính thức ghi riêng là chờ/không đủ điều kiện, không coi XI dự kiến là XI chính thức.
- Chủ động tìm mốc và odds hiện hành từ nguồn cho phép truy cập, ưu tiên HAR/PLAY nếu đã thực sự chạy được, hoặc nguồn công khai trực tiếp được ghi rõ. Phân biệt công cụ thu thập với nhà cái/nguồn gốc, không tính nguồn trùng là độc lập. Không dùng The Odds API, raw API cũ, key hay credit. Không coi snapshot lịch sử là odds hiện hành, không né hạn chế truy cập. Không yêu cầu người dùng nhập KU cho chế độ này.
- Không KU: chế độ AUTO/NO_KU, giữ nguyên trọng số 50/25/25 của chế độ có KU; không tự chuẩn hóa 25/25 thành 50/50, không giả giá KU. Chỉ ghi và so sánh odds gốc cùng mốc/cửa/period/quy tắc và thời điểm; ghi nhà cái, thời gian quan sát, thời gian cập nhật nguồn nếu biết, cách thu thập, loại odds, mốc và dấu. Không đủ giá hiện hành thì chỉ ghi nhận nghiên cứu thiếu dữ liệu, không khóa mã đủ điều kiện. Không suy diễn RLM khi thiếu chuỗi đúng nguồn.
- Phân tích theo 30 tiêu chí, 12 bước, F00–F13, tách bàn/góc/thẻ. Chỉ phân tích các thị trường có dữ liệu phù hợp; ghi thiếu và lý do. Không giả đã chạy HAR/PLAY, đã có XI, mô hình huấn luyện hay đủ trọng số. Hạng U nếu chưa có xác suất hiệu chỉnh kiểm định. Không ép số lượng, không gán hạng hồi tố.
- Kiểm tra lại giờ trước khóa; nếu trận đã bắt đầu trong lúc xử lý thì loại khỏi hồ sơ pre-match. Lưu mã nghiên cứu, nguồn và thời điểm trước trận, mode AUTO/NO_KU, mức đầy đủ dữ liệu, dự báo phụ tách riêng, không đếm trùng cùng trận. Nhóm xiên nghiên cứu chỉ theo điều kiện đã thống nhất trong MASTER; không ép nhóm. Không bảo đảm thắng hoặc dùng hạng chưa kiểm định để tăng tiền.
- UPDATE: hậu kiểm các mã đã khóa, tính riêng AUTO/NO_KU và chế độ KU để so sánh hiệu quả nghiên cứu; giữ nguyên quy tắc thanh toán, mẫu hợp lệ và lịch sử. Không tính lại dự báo trùng. Không sửa trọng số khi chưa kiểm định.

## 3. Giới hạn triển khai hiện tại

- Hạ tầng GitHub 10/10 bước kiểm thử nền tảng. Workflow integration báo prediction_ready=false.
- HAR parser và PLAY HTTP lịch sử đã kiểm thử, chưa xác minh pipeline odds trước trận thực tế, góc/thẻ; chưa có nguồn XI hiện hành tự động đầy đủ; chưa huấn luyện mô hình. Kết nối GitHub hiện có chưa có thao tác dispatch workflow mới được xác nhận. Có thể tìm dữ liệu công khai theo từng yêu cầu nếu truy cập được; nếu thiếu phải báo rõ, không hứa tự lấy đủ mọi trận.
- Không bật cron, không dùng thêm dịch vụ trả phí, không thay đổi các workflow hiện có vì quy ước này.
