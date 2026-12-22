# F1.5 Football Engine — MASTER

Mốc lưu trữ: 22/12/2026 (UTC+7). Phiên bản phương pháp: F1.5. Đây là hồ sơ phục dựng và cập nhật quy trình, không phải mô hình đã huấn luyện. Phần A ghi các quyết định mới; khi có mâu thuẫn với đặc tả lịch sử ở Phần B thì áp dụng Phần A. Không sửa hồi tố hồ sơ dự báo.

## Phần A — Quy định hiện hành và trạng thái hạ tầng

### Phạm vi
- F1.5 độc lập với B1.4/B1.4.4; chỉ dùng chung thư viện kỹ thuật cần thiết. Không dùng dữ liệu, trọng số hay kết quả bóng rổ.
- Năm giải chính: Premier League, La Liga, Bundesliga, Serie A, Ligue 1. Ba giải mở rộng thử nghiệm: Süper Lig, Eredivisie, Primeira Liga. Tách kết quả theo giải và thị trường.
- Giữ nguyên 30 tiêu chí, 12 bước, F00–F13 và các mã lỗi E01–E12 trong Phần B; chưa nâng phiên bản.

### F00/F07 — Mốc kèo và odds
- The Odds API bị loại vĩnh viễn; không gọi, không dùng dữ liệu API cũ làm đầu vào, không yêu cầu key/credit hay chạy PowerShell. Không đưa dữ liệu API thô vào Engine. Hồ sơ quyết định cũ chỉ bảo toàn để kiểm toán.
- Mốc/chiều handicap: ưu tiên xác minh bằng HAR (OddsHarvester) và PLAY (Playwright); đối chiếu đội, sân, thời gian, period, quy tắc thanh toán. Khi khác KU, không tự sửa dấu rồi giữ giá cũ; ghi rõ bất đồng và loại mã chưa xác minh khỏi nhóm chốt. HAR và PLAY có thể đọc cùng một nguồn; không coi là hai nhà cái độc lập.
- Giá HK: giữ tỷ lệ KU/HAR/PLAY = 50/25/25 trong F07, chỉ so sánh cùng mốc/cửa/quy tắc và timestamp phù hợp; không tự tính tổng hợp khi thiếu nguồn hoặc nguồn trùng. Không thay đổi trọng số mô hình khác.
- O1 là snapshot đầu tiên người dùng cung cấp, không phải opening. O2/O3/O4 chỉ ghi khi có bằng chứng đúng nguồn/thời điểm. Không gán RLM từ khác biệt giữa nhà cái.
- Tôn trọng quyền truy cập và điều khoản nguồn. Không bật thu thập định kỳ khi chưa kiểm thử và chưa xác nhận chi phí.

### F02, F08, khóa dự báo và phân hạng
- Phân biệt XI chính thức, XI dự kiến, danh sách tập trung và XI lịch sử. Ghi thời điểm công bố và thời điểm thu thập; cập nhật mô hình chịu tác động khi có XI chính thức. Không gán XI đã xác minh nếu chưa có bằng chứng.
- Phản chứng phải tác động thực sự lên quyết định. Thiếu dữ liệu được ghi rõ, không bịa số liệu, xác suất hoặc EV. Không coi cài/import thư viện là đã khai thác dữ liệu mới hoặc đã huấn luyện mô hình.
- Thang mục tiêu S đến D-: S chỉ khi xác suất thắng đủ đã được hiệu chỉnh và kiểm định trên 80%, đồng thời dữ liệu và phản chứng đạt chuẩn; không bảo đảm kết quả. U = chưa đủ bằng chứng định lượng để xếp hạng. Thang chi tiết A+ đến D- chưa được kiểm định; chưa công nhận cấp xác suất nào. Không gán hạng hồi tố.
- Mỗi trận có hồ sơ nghiên cứu riêng nếu đủ điều kiện. Nhóm xiên mô phỏng ba trận khác nhau; 5–10–15 là giới hạn số nhóm (ceil(N/5)), không ép đủ, không ghép khi thiếu ba trận phù hợp. Chất lượng nhóm được đánh giá riêng. Không dùng hạng chưa kiểm định làm căn cứ tăng tiền.
- Khóa phiên bản, thời điểm, trận, thị trường, mốc, cửa, giá trước trận. UPDATE tất cả batch chưa khóa sổ, không đếm trùng trận hoặc lần cập nhật. Phân biệt W/HW/P/HL/L/invalid/pending; tranh chấp quy tắc giữ pending. Không sửa nhận định cũ theo kết quả.

### Lộ trình và kiểm định
- 100 trận mới: ưu tiên nền tảng và chất lượng dữ liệu; các mốc 300/600/1.000 là đề xuất đánh giá, không tự động nâng phiên bản. Tách dự báo thực tế và backtest theo thời gian; không dùng thông tin tương lai. Chưa có mô hình xác suất hiệu chỉnh, bộ trọng số đã học hay bằng chứng lợi thế.
- Không tính dữ liệu fixtures, tỷ số lịch sử, XI lịch sử là các dự báo mới đã hậu kiểm. Không cộng hai lần Chelsea Batch 014/015.
- Kiểm toán các số liệu lũy kế cũ trước khi sử dụng làm thành tích chính thức. Freiburg Batch 012 thiếu tổng thẻ toàn trận; Augsburg Batch 011 còn tranh chấp cách đếm; Genoa Batch 013 chưa xác minh chốt trước giờ bóng lăn. Xiên 2 Batch 013 không tính thành tích chính thức.

### Hạ tầng đã kiểm tra (GitHub Actions)
| Bước | Workflow/run ID | Kết quả |
|---|---|---|
| 1 | Repository Private, nhánh main | Đã tạo |
| 2 | 50894554067 | HAR 0.20.0, PLAY 1.66.1, Chromium chạy được |
| 3 | 50896907047 | 64 kiểm thử HAR, đọc 380 bản ghi CSV lịch sử qua PLAY |
| 4 | 51036110393 | 2.364 lịch, 353 FT đúng định dạng, 22 tỷ số chưa xác minh; 7/8 giải |
| 5 | 51037720167 | XI lịch sử 11+11 người; StatsBomb, trận 06/04/2024 |
| 6 | 51038851445 | Pandera + DuckDB; 2.364 fixtures, 353 FT, 22 cần xác minh, 0 nghi trùng theo khóa thử nghiệm; 22 cầu thủ XI |

Artifact database ID 17538596447; hết hạn 29/12/2026 10:52 UTC. Các artifact kiểm thử không phải kho lưu trữ lâu dài. Dữ liệu football.json được ghim commit, kết quả mới đến 20/09/2026, thiếu Süper Lig; chưa dùng làm kết quả đêm 20/12. HAR/PLAY chưa kiểm chứng lấy odds trước trận, góc/thẻ; nguồn XI hiện hành, dữ liệu xG/sự kiện mới và pipeline tự động chưa tích hợp. Không bật lịch chạy tự động.

### Phạm vi hồ sơ lưu kèm
- `history_state_010.json` và `history_008_010.json`: bản phục dựng từ ngày 19/12; giữ nguyên số liệu cũ, chưa kiểm chứng độc lập.
- `F1.5_Batch_011_pre_match.json` và `F1.5_UPDATE_011.json`: giữ nguyên nội dung gốc, chỉ dùng làm bằng chứng lịch sử.
- `history_012_015.json`: bản chép lại các quyết định và hậu kiểm đã công bố trong cuộc trò chuyện, không phải kết quả mới xác minh.
- Đợt 001–007 chỉ có thông tin tổng hợp trong bản phục dựng hiện có; chưa lưu toàn bộ hồ sơ chi tiết vào gói này. Không đưa bản trích xuất toàn văn, ảnh, raw API, khóa truy cập hay dữ liệu bóng rổ vào repository.

---

## Phần B — Đặc tả gốc phục dựng ngày 19/12/2026 (giữ nguyên để đối chiếu)

# F1.5 — Hồ sơ phục dựng quy trình

Mốc: UPDATE đợt 010, ngày 19/12/2026. Nguồn: F1.5.docx. Đây là đặc tả quy trình và lịch sử dự báo, không phải mô hình AI đã huấn luyện. Các kết quả lịch sử là nội dung trong file, chưa được kiểm chứng độc lập. Không nâng phiên bản. Không tính tiền, ROI hoặc giả định giao dịch thực tế. Bóng đá độc lập với B1.4.4.

## Quy trình 12 bước (nguồn: khối 06373–06671)

1. Xác minh đúng trận, giải, giờ UTC+7, sân, phạm vi, luật thị trường, nguồn và thời điểm; giữ odds gốc; không tự sửa dữ liệu.
2. Bối cảnh: BXH, mục tiêu, thể thức, động lực, lịch tiếp theo, tâm lý, HLV, ngày nghỉ, tải thi đấu, di chuyển, sân và thời tiết.
3. Định lượng: 5–10 trận gần nhất, đúng sân, toàn mùa, từng đấu trường, đối thủ tương đồng, H2H nếu còn phù hợp. Bàn: GF/GA, xG/xGA, npxG/npxGA, cú sút, Big Chances, thủ môn, bóng chết. Góc: hưởng/chịu, tạt, sút bị chặn, chiều rộng, vào 1/3 cuối và vòng cấm. Thẻ: phạm lỗi, lỗi phải chịu, tranh chấp, lỗi chiến thuật, thẻ/lỗi, trọng tài, nguy cơ treo giò. Phân phối, trung vị, độ lệch chuẩn, ngoại lệ, độ nhạy; hiệu chỉnh chất lượng đối thủ, không đồng nhất trung bình với xác suất.
4. Game State: sáu đoạn 15 phút; hòa/dẫn/bị dẫn 1 hoặc nhiều bàn, quân số. Phản ứng hai đội trong 10–15 phút sau bàn, thẻ đỏ, thay người, penalty, VAR. Chuẩn hóa sự kiện theo phút trong trạng thái. Tách sức ép, bàn, góc và thẻ.
5. Định tính: lối chơi, sơ đồ, pressing, phòng ngự thấp, chuyển trạng thái, bóng chết, tương khắc vị trí, vai trò cầu thủ và người thay thế; tránh tính trùng tác động nhân sự dài hạn.
6. Nguồn chuyên môn: CLB, họp báo hai HLV, báo địa phương, nhà báo, thống kê. Ghi luận điểm, căn cứ, kiểm chứng, phản chứng, thị trường chịu tác động và hậu kiểm.
7. Odds: O0 mở cửa; O1 người dùng gửi lần đầu; O2 cập nhật trước XI; O3 sau XI; O4 đóng cửa. So đúng nhà cái, thị trường, thời điểm; phân biệt đổi giá/mốc. Không suy diễn dòng tiền hay bẫy khi thiếu bằng chứng.
8. Tổng hợp độc lập 6 thị trường (HDC/Tổng bàn, góc, thẻ). Phân phối dự báo và độ bất định nếu đủ dữ liệu. Sáu nhóm thông tin: định lượng, định tính, nhân sự, Game State, thị trường, chuyên gia. Chưa có trọng số được kiểm định; không bịa EV/xác suất.
9. Phản biện nhiều kịch bản (bàn sớm hai phía, hòa muộn, sụp đổ, xoay tua, hiệu suất hồi quy, bỏ ngoại lệ, XI, nguồn trái chiều). Phản chứng phải ảnh hưởng quyết định, không chỉ ghi chú.
10. Công tắc XI: OFF chưa có; ON* dự kiến/chưa xác minh; ON xác minh XI chính thức hai đội. Chạy lại phần chịu tác động, đối chiếu odds. Live là quy trình riêng, không trộn dữ liệu pre-match.
11. Mỗi trận có nhận định riêng và hồ sơ trước trận; lưu cả mã không được tuyển. Hạng S/A/B/C/D mô tả chất lượng bằng chứng, không phải xác suất; C/D không đạt tuyển chọn, B cần phản biện thêm. Số nhóm dự báo mục tiêu theo quy tắc 5–10–15–20, không trùng trận, không ép đủ khi thiếu dữ liệu; chỉ một nhóm nếu yêu cầu riêng. Quy tắc 3 trận khác nhau giới hạn trường hợp dưới 3 trận. Kiểm tra F00 chính xác mã nguồn trước phát hành; đánh dấu không hợp lệ nếu không khớp.
12. UPDATE: kết quả chính thức HT/FT, bàn/góc/thẻ, xG, cơ hội, diễn biến, XI và chiến thuật. Giữ mã chốt/odds/thời điểm; không tính trùng Q cũ. Đánh giá đúng/sai luận điểm và cả mã bị loại; phân loại A bộ phân tích, B dữ liệu, C biến số trận; dùng E01–E12. Sửa lỗi xác minh/công thức ngay; thay đổi trọng số/biến/thuật toán cần kiểm thử ngoài mẫu. Thống kê tách nhận định lẻ, thị trường, S–D, nhóm được tuyển/bị loại, kết quả nhóm dự báo và lỗi vận hành. Giữ nhật ký phiên bản.

Dữ liệu thiếu ghi đúng nhãn [Thiếu dữ liệu - cần kiểm tra trước giờ bóng lăn] và nguyên nhân. Phân biệt đã xác minh, đã tính toán, không khả dụng sau tìm kiếm, chưa tra cứu. Không gán số liệu giả. Chỉ kiểm định bằng dự báo thử nghiệm khi chưa đủ căn cứ.

## Checklist 30 mục mới nhất (khối 06634–06671)

1. Đúng trận, giờ, sân, thể thức
2. Đúng phạm vi và quy định thị trường
3. Bảng xếp hạng, động lực
4. Lịch tiếp theo, thể lực, di chuyển
5. Thời tiết và mặt sân
6. 5–10 trận gần nhất
7. Dữ liệu đúng sân
8. Dữ liệu toàn mùa và từng đấu trường
9. Chất lượng đối thủ
10. Bàn thắng, xG, xGA, hiệu suất
11. Góc hưởng, góc chịu và chỉ số tấn công
12. Thẻ, lỗi và trọng tài
13. Phân phối, độ lệch chuẩn, ngoại lệ
14. Phân bố sự kiện theo phút
15. Game State khi dẫn, hòa, bị dẫn
16. Ảnh hưởng thẻ đỏ và thay người
17. Phản ứng sau bàn thắng
18. Lối chơi và sơ đồ
19. Tương khắc chiến thuật
20. Vai trò cầu thủ và người thay thế
21. Họp báo HLV hai đội
22. Báo chí địa phương và chuyên gia
23. Kiểm chứng các luận điểm trái chiều
24. Đối chiếu odds và biến động mốc
25. Xác minh XI chính thức
26. Phân tích tất cả thị trường được cung cấp
27. Phân phối xác suất và độ bất định
28. Kiểm tra các kịch bản bất lợi
29. So sánh với dự báo cơ sở
30. Xếp hạng, lựa chọn và lưu hồ sơ

## Hệ thống module — kiến trúc mục tiêu, chưa xác nhận triển khai (07050–07166)

| Mã | Chức năng |
|---|---|
| F00 | Data Quality: đúng trận/đội/thị trường/dấu chấp/mốc/giá/phiên bản, nguồn và thời gian |
| F01 | Sức mạnh đội bóng |
| F02 | Cầu thủ và đội hình |
| F03 | Chiến thuật |
| F04 | Game State |
| F05 | H2H và tương khắc |
| F06 | Ngoại cảnh |
| F07 | Thị trường |
| F08 | Kịch bản trận đấu |
| F09 | Trọng tài và kỷ luật |
| F10 | Historical Backtesting |
| F11 | Adaptive Learning |
| F12 | Model Comparison |
| F13 | Performance & Version Control |

G-Model: bàn, tỷ số, cách biệt; ứng viên Poisson, Dixon–Coles, Elo/xG hiệu chỉnh. C-Model: góc hưởng/chịu, áp lực, tạt, sút bị chặn, Game State, Negative Binomial. Y-Model: thẻ vàng, lỗi, cầu thủ, trọng tài, bối cảnh, phân phối theo phút và tỷ số. Không chia sẻ trọng số giữa 3 mô hình. Chưa được huấn luyện/kiểm định.

Kiến trúc dữ liệu dự kiến: DuckDB; matches, teams, team_stats, players, player_stats, lineups, injuries, events, referees, game_states, odds_history, expert_reports, predictions, results, postmortems, model_versions. Mỗi bản ghi có nguồn, thời điểm xảy ra và thời điểm biết được để ngăn rò rỉ thông tin tương lai.

Thư viện từng khảo sát: SoccerData, StatsBomb Open Data/StatsBombPy, OpenFootball, Penaltyblog, Socceraction, DuckDB, Pandera, Statsmodels, scikit-learn. Kiểm tra giấy phép dữ liệu, khả năng truy cập, môi trường thực thi và tích hợp trước khi tuyên bố sẵn sàng. Không coi fork/cài thư viện là huấn luyện. Không cần DL/RL hiện tại. So sánh baseline thống kê, sức mạnh, nhân sự, Game State, ML, F1.5 tổng hợp trên cùng dữ liệu ngoài mẫu; ghi MAE, Brier, Log Loss, calibration khi thích hợp và có dự báo xác suất đã lưu.

## Mã lỗi E01–E12 (04869)

E01 dữ liệu; E02 thực lực; E03 chiến thuật; E04 động lực; E05 nhân sự; E06 thể lực; E07 odds; E08 trọng tài; E09 diễn biến; E10 biến động ngẫu nhiên; E11 xác suất; E12 thiên kiến/tuyển chọn.

## Trạng thái sau UPDATE 010 (07310–07472)

- F1.5: 24 đầu ra, 9 ăn đủ, 2 ăn nửa, 1 hoàn, 10 thua đủ, 1 thua nửa, 1 không hợp lệ; 11/23 hợp lệ = 47,83%, 11/24 toàn đầu ra = 45,83%.
- Xiên F1.5: 1 ăn, 4 thua, 1 lỗi; 1/5 hợp lệ = 20%, 1/6 mọi lần lập = 16,67%. Toàn lịch sử hợp lệ 2/15 = 13,33%; đợt 005 chưa xác nhận. Mục tiêu cũ 30%, chưa đạt; không suy ra xác suất tương lai từ mẫu nhỏ.
- Đợt 009: sửa Kauno–Freiburg 0–2 thành 0–3, Nordsjælland–KuPS 5–0 thành 5–1; 8/18 ăn, nhóm tuyển 5/12 và nhóm bị loại 3/6. Khâu tuyển chọn chưa chứng minh cải thiện.
- Đợt 010: Frosinone–Lazio Xỉu thẻ thua nửa; Bayern–Bremen Xỉu bàn ăn đủ; Lecce +2.5 góc không có trong O1 (Lecce -2.5 @0.99, Inter +2.5 @0.91). Không đổi hồi tố, ghi lỗi F00, xiên không hợp lệ.
- Ưu tiên F00 xác minh mã; F04 dữ liệu sự kiện từng phút; F09 phân phối thẻ, không chỉ trung bình; F12 so sánh tuyển chọn; F13 tách FT tạm thời/chính thức.
- Đợt 008: lỗi dự báo góc do chỉ nhìn trung bình, bỏ qua phản ứng cả hai đội. Đợt 009: chất lượng đối thủ, handicap sâu, phòng ngự, XI ảnh hưởng quyết định, tuyển chọn. Đợt 010: lỗi đầu ra F00, phân phối thẻ sớm, bàn và góc độc lập.

## Giới hạn và bàn giao

File Word không có tệp CSV/JSON/mã nguồn nhúng. Bản ghi toàn văn trích xuất giữ thứ tự khối và bảng nhưng không lưu hình ảnh, liên kết và định dạng gốc; giữ lại DOCX nguyên bản. `state.json` là trạng thái tổng hợp; `predictions_008_010.json` là 24 đầu ra được khôi phục từ các bảng chốt/hậu kiểm, không phải log giao dịch; các odds chưa đọc chắc được để null, các tỷ số tạm thời có ghi chú. Lịch sử đợt 001–007 nằm trong bản trích xuất, chưa được chuẩn hóa hoàn toàn. Không khẳng định mã nguồn, database, trọng số hoặc tệp tham chiếu đã khôi phục. F1.6 chỉ khi pipeline, database và kiểm soát dữ liệu được tích hợp và kiểm tra thật; F1.7 kiểm thử; F2.0 mô hình riêng; F3.0 thích ứng có kiểm chứng. Các mốc này là đề xuất trong tài liệu, không phải phiên bản đã vận hành.
