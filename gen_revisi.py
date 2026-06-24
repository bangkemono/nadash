#!/usr/bin/env python3
"""Generate revised BAB IV document matching original style (no bold, gambar→deskripsi)."""

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_LINE_SPACING, WD_ALIGN_PARAGRAPH
import re

doc = Document()

# ── Global defaults ──────────────────────────────────────────────────
style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(12)
style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
style.paragraph_format.space_after = Pt(0)
style.paragraph_format.space_before = Pt(0)

# ── Helper: add paragraph with mixed runs (NO bold) ──────────────────
def p(text, font_name='Times New Roman', font_size=Pt(12), alignment=None, first_line_indent=None):
    """
    Add a paragraph. Syntax in text:
      `code`     → Courier New 10pt
      _italic_   → italic TnR
      Gambar X.Y → italic (auto-detected pattern)
    """
    p = doc.add_paragraph()
    if alignment is not None:
        p.alignment = alignment
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    if first_line_indent:
        pf.first_line_indent = first_line_indent

    pattern = r'(`[^`]+`)|(_[^_]+_)'
    last_end = 0
    for match in re.finditer(pattern, text):
        start, end = match.start(), match.end()
        if start > last_end:
            run = p.add_run(text[last_end:start])
            run.font.name = font_name
            run.font.size = font_size
        token = match.group(0)
        if token.startswith('`'):
            content = token[1:-1]
            r = p.add_run(content)
            r.font.name = 'Courier New'
            r.font.size = Pt(10)
        elif token.startswith('_'):
            content = token[1:-1]
            r = p.add_run(content)
            r.font.name = font_name
            r.font.size = font_size
            r.italic = True
        last_end = end
    if last_end < len(text):
        run = p.add_run(text[last_end:])
        run.font.name = font_name
        run.font.size = font_size
    return p

def empty():
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    return p

def gambar(label):
    """Gambar reference line, italic."""
    return p(f'_{label}_')

# ══════════════════════════════════════════════════════════════════════
# BAB IV — PEMBAHASAN
# ══════════════════════════════════════════════════════════════════════

empty()
empty()
p('BAB IV')
p('PEMBAHASAN')
empty()

# ── 4.1 ──────────────────────────────────────────────────────────────
empty()
p('4.1 Metode Pengembangan')
empty()

gambar('Gambar 4.1 Agile Methodology')
p(
    'Dalam mengembangkan platform _Web Application Firewall_ (WAF) '
    'berbasis deteksi anomali ini, penelitian menerapkan kerangka kerja _Software '
    'Development Life Cycle_ (SDLC) menggunakan metodologi _Agile_. Pemilihan '
    'pendekatan _Agile_ didasarkan pada karakteristik pengembangan _machine '
    'learning_ yang sangat dinamis, di mana kalibrasi model deteksi dan penyesuaian '
    'parameter antarmuka perlu dilakukan secara iteratif.'
)
p(
    'Metodologi ini memungkinkan pengembangan elemen jaringan secara '
    'bertahap dan fleksibel. Siklus hidup pengembangan sistem pada penelitian ini '
    'dipecah ke dalam tiga fase iterasi utama, yaitu:'
)

p('4.1.1 Fase Perancangan dan Analisis Kebutuhan (_Design_)')
p(
    'Fase ini berfokus pada studi infrastruktur aplikasi web yang akan '
    'dilindungi. Pada tahap ini, dilakukan pendefinisian spesifikasi fungsional '
    'dashboard, perancangan arsitektur agen sebagai _reverse proxy_, serta pemilihan '
    'tumpukan teknologi (_tech stack_) kontainerisasi.'
)

p('4.1.2 Fase Implementasi (_Implementation_)')
p(
    'Tahap ini merupakan proses konversi rancangan arsitektur ke dalam bentuk '
    'elemen perangkat lunak yang fungsional, meliputi:'
)
p(
    '(1) Pengembangan Agen WAF, yaitu mengonfigurasi agen FastAPI sebagai '
    '_reverse proxy_ yang menangkap _request_ HTTP dan meneruskannya ke '
    'backend untuk analisis, serta mengimplementasikan mekanisme IP '
    '`blacklist`/`whitelist` dengan `iptables`. '
    '(2) Implementasi _Machine Learning_, yaitu melatih LSTM _Autoencoder_ untuk '
    'ekstraksi fitur dan _Isolation Forest_ untuk klasifikasi anomali pada '
    '_request_ HTTP. '
    '(3) Manajemen Basis Data, yaitu mengonfigurasi PostgreSQL dan ekstensi '
    'TimescaleDB untuk menyimpan _log_ trafik HTTP. '
    '(4) Pengembangan Dashboard, yaitu membangun antarmuka visualisasi '
    'menggunakan SvelteKit.'
)

p('4.1.3 Fase Pengujian dan Evaluasi (_Testing & Integration_)')
p(
    'Pengujian integrasi dilakukan di dalam lingkungan _testbed_ terisolasi. '
    'Pengujian meliputi skenario injeksi serangan HTTP (seperti _SQL injection_, '
    'XSS, _command injection_) untuk memverifikasi tingkat akurasi deteksi dari '
    'model dua tahap LSTM _Autoencoder_ dan _Isolation Forest_.'
)

# ── 4.2 ──────────────────────────────────────────────────────────────
empty()
p('4.2 Analisis Kebutuhan Sistem')
empty()

p(
    'Dalam merancang sebuah WAF, analisis kebutuhan sistem menjadi fondasi '
    'utama untuk menentukan bagaimana perangkat lunak akan memproses dan '
    'menganalisis trafik HTTP. Pengembangan _platform_ ini ditujukan untuk '
    'mengatasi keterbatasan pada WAF konvensional berbasis aturan statis, dengan '
    'beralih pada pemodelan perilaku _request_ HTTP secara _real-time_ '
    'menggunakan arsitektur dua tahap.'
)

p('4.2.1 _Use Case_ Sistem')
gambar('Gambar 4.2 Diagram use case dashboard')
p(
    'Gambar 4.2 memperlihatkan diagram _use case_ yang menggambarkan '
    'interaksi ketiga aktor dengan sistem. Sistem memiliki tiga aktor utama yang '
    'masing-masing memiliki peran dan interaksi yang berbeda dengan sistem. '
    'Aktor pertama adalah _admin_ yang bertanggung jawab mengelola seluruh '
    'aspek sistem. _Admin_ dapat melakukan _login_ untuk mengakses _dashboard_, '
    'melihat statistik lalu lintas secara _real-time_, mengelola situs yang dilindungi '
    'beserta konfigurasi _upstream_-nya, mengelola daftar IP `blacklist` dan '
    '`whitelist`, melihat riwayat seluruh _request_ yang telah dianalisis, memantau '
    'status modul deteksi, serta mengelola pengguna _admin_ lainnya.'
)
p(
    'Aktor kedua adalah WAF _agent_ yang bertindak sebagai garda terdepan '
    'sistem. _Agent_ melakukan _auto-registrasi_ ke _backend_ saat pertama kali '
    'dijalankan, mengambil konfigurasi _upstream_ URL dari _backend_, mengirim '
    'setiap _request_ HTTP yang masuk untuk dianalisis melalui _endpoint_ `ingest`, '
    'menyinkronkan daftar IP _ban_ secara periodik, serta mengirimkan metrik '
    'berupa CPU, RAM, dan _throughput_ ke _backend_.'
)
p(
    'Aktor ketiga adalah _end user_ yaitu pengguna akhir yang _request_-nya '
    'diproksi oleh WAF _agent_. _End user_ tidak berinteraksi langsung dengan '
    'sistem WAF melainkan hanya menerima respons berupa halaman yang diminta '
    'jika _request_ dianggap normal atau halaman blokir jika _request_ terdeteksi '
    'sebagai serangan.'
)

p('4.2.2 Spesifikasi Kebutuhan Teknis')
p(
    'Kebutuhan non-fungsional menitikberatkan pada aspek ketahanan '
    '(_reliability_), isolasi proses, dan kecepatan perenderan antarmuka di '
    'lingkungan _server_. Infrastruktur _backend_ dan _frontend_ dibangun '
    'menggunakan paradigma _microservices_ terisolasi guna menghindari titik '
    'kegagalan tunggal (_Single Point of Failure_). Spesifikasi _tech stack_ yang '
    'digunakan untuk membangun ekosistem _dashboard_ ini meliputi:'
)
p(
    '1) _Dashboard_ berbasis web menggunakan SvelteKit dan FastAPI dengan '
    'arsitektur _Server-Side Rendering_. '
    '2) _Server_ Linux dengan orkestrasi Docker dan Docker Compose. '
    '3) Basis data PostgreSQL dengan ekstensi TimescaleDB untuk menangani '
    'trafik HTTP bervolume tinggi. '
    '4) Pemisahan layanan antara agen WAF (_reverse proxy_) dengan _backend_ '
    '(inferensi ML).'
)
p(
    'Secara keseluruhan, pemenuhan spesifikasi dapat memastikan bahwa '
    'platform _dashboard_ memiliki struktur yang kokoh untuk diimplementasikan di '
    'sebuah _server_. Pemilihan teknologi berbasis kontainerisasi dan basis data '
    'deret-waktu menjamin skalabilitas sistem dalam menangani laju data analitik '
    'jaringan. Infrastruktur ini kemudian dipersiapkan untuk diterapkan ke dalam '
    'sebuah topologi jaringan target pada tahapan sistem selanjutnya.'
)

# ── 4.3 ──────────────────────────────────────────────────────────────
empty()
p('4.3 Arsitektur Sistem dan Topologi Jaringan')
empty()

p(
    'Perancangan infrastruktur WAF pada lingkungan _enterprise_ seperti Telkom '
    'Test House menuntut tingkat keandalan yang tinggi. Sistem keamanan tidak '
    'boleh menjadi penyebab terjadinya degradasi kualitas layanan pada aplikasi '
    'yang dilindungi.'
)

p('4.3.1 Perancangan Topologi NIDS _Out-of-Band_ (OOB)')
gambar('Gambar 4.3 Diagram Alur Agent Reverse Proxy')
p(
    'Gambar 4.3 memperlihatkan alur kerja agen sebagai _reverse proxy_ beserta '
    'seluruh tahapan pemeriksaan yang dilakukan. WAF _Agent_ berperan sebagai '
    '_reverse proxy_ yang ditempatkan di depan _server_ aplikasi _upstream_. '
    'Setiap _request_ HTTP yang masuk ke agen akan melalui alur pemeriksaan '
    'yang ketat sebelum diteruskan ke tujuan. Alur ini dimulai dengan pemeriksaan '
    'IP _ban_ menggunakan _in-memory cache_. Jika IP sumber terdaftar dalam '
    '_whitelist_, _request_ langsung diteruskan ke _upstream_ tanpa melalui proses '
    'deteksi lebih lanjut. Sebaliknya, jika IP terdaftar dalam _blacklist_, _request_ '
    'langsung ditolak dengan respons 403 tanpa menghabiskan sumber daya '
    '_backend.'
)
p(
    'Untuk _request_ yang tidak termasuk dalam _blacklist_ maupun _whitelist_, agen '
    'mengirimkan data _request_ ke _backend_ melalui _endpoint_ '
    '`POST /api/v1/agent/ingest` dengan _timeout_ dua detik. _Backend_ kemudian '
    'melakukan serangkaian analisis yang mencakup ML _inference_, _signature '
    'detection_, _bot detection_, _rate limiting_, dan _GeoIP lookup_. Jika _backend_ '
    'tidak merespon dalam batas waktu atau mengalami kegagalan, agen secara '
    'otomatis menjalankan _fallback detection_ lokal menggunakan aturan _regex_ '
    'sederhana untuk memastikan sistem tetap dapat beroperasi meskipun '
    '_backend_ sedang terganggu.'
)
p(
    'Agen juga bertanggung jawab untuk menyinkronkan daftar IP _blacklist_ '
    'dan _whitelist_ dari _backend_ setiap 15 detik. Daftar ini disimpan dalam '
    '_cache in-memory_ untuk pemeriksaan cepat dan juga diterapkan ke `iptables` '
    'jika tersedia. Mekanisme _auto-registrasi_ memungkinkan agen mendaftarkan '
    'dirinya ke _backend_ saat pertama kali dijalankan menggunakan _bootstrap key_, '
    'yang kemudian menghasilkan _API key_ unik yang disimpan secara persisten.'
)

p('4.3.2 Interkoneksi Layanan dan Implementasi NFV')
gambar('Gambar 4.4 Interkoneksi microservices')
p(
    'Gambar 4.4 memperlihatkan interkoneksi antar layanan dalam arsitektur '
    '_microservices_. Seluruh layanan berjalan dalam arsitektur _microservices_ yang '
    'terhubung melalui jaringan internal Docker _bridge_. Nginx bertindak sebagai '
    '_entry point_ tunggal pada port 80 yang merutekan lalu lintas berdasarkan '
    '_prefix path_. Semua _request_ dengan _prefix_ `/api` diteruskan ke _backend_ '
    'FastAPI pada port 8000, sementara _request_ lainnya diteruskan ke _frontend_ '
    'SvelteKit pada port 5173. Dengan konfigurasi ini, hanya port 80 yang perlu '
    'dibuka ke _host_ dan publik, sementara seluruh layanan _backend_ tetap aman '
    'di jaringan internal.'
)
p(
    'Backend berkomunikasi dengan TimescaleDB melalui koneksi _pool_ '
    '`asyncpg` dengan ukuran minimum dua dan maksimum enam belas koneksi. '
    'Setiap _endpoint_ dashboard mengeksekusi beberapa kueri secara paralel '
    'menggunakan `asyncio.gather` untuk meminimalkan latensi. Agen '
    'berkomunikasi dengan _backend_ melalui HTTP dengan _header_ '
    '`X-WAF-Agent-Key` untuk autentikasi. _Endpoint_ khusus '
    '`GET /api/sites/config` digunakan agen untuk mengambil konfigurasi '
    '_upstream_ URL saat _startup_, sehingga agen tidak memerlukan konfigurasi '
    '_upstream_ secara _hardcoded_.'
)

gambar('Gambar 4.5 Tampilan kode compose.yaml')
p(
    'Berdasarkan Gambar 4.5, Docker Compose mendefinisikan empat layanan '
    'yang saling terhubung dalam satu jaringan internal _bridge_. Layanan pertama '
    'adalah _database_ yang menggunakan _image_ TimescaleDB versi PostgreSQL 18 '
    'dengan nama kontainer `waf_db`. Layanan kedua adalah _backend_ yang '
    'dibangun dari direktori `./backend` dengan nama kontainer `waf_backend`. '
    'Layanan ketiga adalah _frontend_ yang dibangun dari direktori `./frontend` '
    'dengan nama kontainer `waf_frontend`. Layanan keempat adalah Nginx yang '
    'menggunakan versi `nginx:alpine` sebagai _reverse proxy_. Seluruh layanan '
    'terhubung dalam jaringan internal yang menggunakan _driver bridge_, sehingga '
    'komunikasi antar kontainer berlangsung secara aman dan terisolasi dari '
    'jaringan luar.'
)

# ── 4.4 ──────────────────────────────────────────────────────────────
empty()
p('4.4 Implementasi Sistem Deteksi dan Pemrosesan Sinyal Trafik')
empty()

p(
    'Tahapan paling fundamental dalam _platform_ WAF adalah proses deteksi '
    'anomali pada _request_ HTTP. Sistem mengadopsi arsitektur dua tahap '
    '(_two-stage detection architecture_): ekstraksi fitur menggunakan LSTM '
    '_Autoencoder_ dan klasifikasi anomali menggunakan _Isolation Forest_ atau '
    '_One-Class SVM_.'
)

p('4.4.1 Akuisisi Data secara Asinkron melalui Layanan Agen')
gambar('Gambar 4.6 Sequence Diagram Deteksi End-to-End')
p(
    'Gambar 4.6 memperlihatkan alur deteksi _end-to-end_ dalam bentuk '
    '_sequence diagram_. Proses deteksi dimulai ketika agen menerima _request_ '
    'HTTP dari klien. Agen mengumpulkan _metadata request_ yang meliputi '
    'alamat IP sumber dan tujuan, metode HTTP, URI yang diminta, nilai '
    '_User-Agent_, dan panjang konten. Data ini dikirim ke _backend_ dalam format '
    'JSON melalui _endpoint_ `POST /api/v1/agent/ingest` dengan _timeout_ dua '
    'detik. Backend kemudian melakukan serangkaian pemeriksaan secara asinkron '
    'dan paralel.'
)
p(
    'Langkah pertama adalah ML _detection_. URI yang telah di-*decode* '
    'digabung dengan metode HTTP menjadi string lengkap seperti '
    '`GET /path HTTP/1.1` yang kemudian di-_tokenisasi_ secara _char-level_ '
    'dan diproses oleh LSTM _autoencoder_ yang menghasilkan vektor laten. '
    'Vektor ini kemudian diklasifikasikan oleh _Isolation Forest_ untuk menentukan '
    'apakah _request_ tersebut normal atau anomali. Langkah kedua adalah '
    '_signature detection_ menggunakan aturan _regex_ yang mendeteksi pola '
    'serangan spesifik pada URI. Langkah ketiga adalah _bot detection_, di mana '
    '_User-Agent_ diklasifikasikan ke dalam kategori _browser_, _bot_ terkenal, '
    '_headless browser_, atau _crawler_ agresif. Langkah keempat adalah _rate '
    'limiting_ yang memeriksa jumlah _request_ dari IP yang sama dalam jendela 60 '
    'detik dengan _threshold_ 100 _request_. Langkah kelima adalah _GeoIP lookup_ '
    'menggunakan _database_ MaxMind GeoLite2 untuk menambahkan informasi '
    'geografis ke setiap _log_.'
)
p(
    'Seluruh hasil deteksi dari kelima komponen digabungkan dengan aturan '
    'bahwa tindakan akhir adalah `block` jika salah satu komponen mendeteksi '
    'anomali dan skor akhir adalah nilai maksimum dari seluruh skor komponen. '
    'Semua informasi kemudian disimpan ke tabel `waf_logs` di TimescaleDB untuk '
    'keperluan analisis dan dashboard.'
)

p('4.4.2 Inferensi Model LSTM _Autoencoder_ dan Klasifikasi Anomali')
gambar('Gambar 4.7 Kode inference LSTM Autoencoder')
p(
    'Gambar 4.7 memperlihatkan alur inferensi ML dari input _request_ hingga '
    'keputusan akhir. Proses inferensi ML dimulai dengan _tokenisasi_ input '
    '_request_ menggunakan _char-level_ `Tokenizer` dari Keras yang telah di-_fit_ '
    'pada data _training_. `Tokenizer` mengonversi setiap karakter dalam string '
    '_request_ menjadi indeks _integer_ berdasarkan _vocabulary_ yang telah '
    'dipelajari. Sekuens _integer_ yang dihasilkan kemudian di-_padding_ menjadi '
    'panjang tetap 50 _token_ untuk memastikan keseragaman dimensi input.'
)
p(
    'Sekuens yang telah dipadankan dimasukkan ke _layer_ _Embedding_ 16 '
    'dimensi yang memetakan setiap indeks _token_ ke vektor padat. Selanjutnya, '
    'dua _layer_ LSTM dengan 128 dan 64 unit memproses sekuens tersebut secara '
    'berurutan. _Layer_ LSTM kedua menghasilkan vektor laten berdimensi 64 yang '
    'merupakan representasi padat dari pola _request_. Proses _encoding_ ini efektif '
    'mereduksi dimensi input yang tinggi menjadi representasi yang lebih '
    'informatif dan mudah dipisahkan.'
)
p(
    'Vektor laten 64-dimensi ini kemudian menjadi fitur input untuk _classifier_ '
    '_Isolation Forest_. Jika _Isolation Forest_ memberikan prediksi `-1` yang '
    'menandakan anomali, _request_ dianggap mencurigakan dan diberikan skor '
    '`1.0`. Sebaliknya, prediksi `1` yang menandakan normal menghasilkan skor '
    '`0.0`. Kombinasi _autoencoder_ dan _Isolation Forest_ ini memungkinkan '
    'deteksi serangan tanpa memerlukan _dataset_ serangan berlabel untuk '
    'pelatihan.'
)
p(
    'Selain pendekatan ML, dikembangkan pula aturan deteksi berbasis '
    '_signature_ yang mendeteksi pola serangan spesifik menggunakan _regular '
    'expression_. Aturan ini mencakup _SQL Injection_ seperti pola `union-select`, '
    '_or_-_tautology_, dan komentar SQL; XSS seperti _tag_ `<script>`, atribut '
    '`onerror`, dan protokol `javascript:`; _path traversal_ seperti `../`, akses '
    'file sensitif seperti `/etc/passwd` dan `/proc/self/environ`; serta _command '
    'injection_ dengan karakter pipa (`|`) dan ampersand (`&`). Setiap pola '
    'memiliki bobot skor antara `0.80` hingga `0.99` dan _request_ diblokir jika '
    'skor mencapai atau melampaui _threshold_ `0.80`.'
)

# ── 4.5 ──────────────────────────────────────────────────────────────
empty()
p('4.5 Implementasi _Database_')
empty()

p(
    'Implementasi _database_ merupakan fondasi infrastruktur _platform_ WAF '
    'yang menangani penyimpanan seluruh data operasional mulai dari konfigurasi '
    'situs, _log request_ yang dianalisis, metrik agen, hingga daftar IP yang '
    'diblokir. Sistem menggunakan TimescaleDB yang dibangun di atas PostgreSQL '
    'untuk mengakomodasi kebutuhan penyimpanan data deret-waktu (_time-series_) '
    'seperti _log request_ dan metrik agen, sekaligus data relasional seperti data '
    '_admin_ dan situs. Pendekatan _hybrid_ ini memungkinkan sistem untuk '
    'memanfaatkan fitur _hypertable_ TimescaleDB untuk kueri deret-waktu yang '
    'efisien sekaligus mempertahankan kemampuan relasional PostgreSQL untuk '
    'data konfigurasi.'
)

p('4.5.1 _Entity Relationship Diagram_ (ERD) dan Skema Data')
gambar('Gambar 4.8 Entity Relationship Diagram (ERD) pada dashboard')
p(
    'Basis data sistem terdiri dari empat tabel utama yang saling berelasi. Tabel '
    '`admins` menyimpan informasi pengguna _admin_ dengan `username` unik dan '
    '`password` yang di-_hash_ menggunakan bcrypt. Tabel `sites` menyimpan '
    'konfigurasi situs yang dilindungi termasuk nama, target IP, _upstream_ URL, '
    'dan _API key_ agen yang di-_generate_ secara acak. Tabel `waf_logs` merupakan '
    'tabel _hypertable_ TimescaleDB yang menyimpan seluruh _log request_ beserta '
    'hasil analisis seperti skor, tindakan, lokasi geografis, dan status _rate '
    'limiting_. Tabel `history` juga merupakan _hypertable_ yang menyimpan metrik '
    'agen meliputi CPU, RAM, dan _throughput_.'
)
p(
    'Selain keempat tabel utama tersebut, terdapat tabel `ip_bans` yang '
    'menyimpan daftar alamat IP yang masuk dalam _blacklist_ atau _whitelist_. '
    'Tabel ini memiliki _constraint_ `CHECK` untuk memvalidasi nilai kolom `list` '
    'hanya berisi `blacklist` atau `whitelist` serta _constraint_ `UNIQUE` pada '
    'kolom `ip` untuk memastikan satu alamat IP hanya memiliki satu entri. Tabel '
    '`waf_logs` dan `history` menggunakan TimescaleDB _hypertable_ yang '
    'dipartisi berdasarkan kolom `time`, sehingga kueri berdasarkan rentang waktu '
    'menjadi sangat efisien. Indeks komposit pada kolom `time` dan `action` '
    'mempercepat kueri dashboard yang menampilkan jumlah _request_ per '
    'tindakan dalam 24 jam terakhir.'
)

p('4.5.2 Migrasi dan _Seeding_')
gambar('Gambar 4.9 Kode untuk database seeding')
p(
    'Migrasi skema _database_ dikelola menggunakan Alembic yang terintegrasi '
    'dengan SQLAlchemy _async_. Migrasi berjalan otomatis setiap kali kontainer '
    'backend dimulai sehingga skema _database_ selalu sinkron dengan versi kode '
    'terbaru. _Seeding_ data awal dilakukan melalui _file_ `init.sql` yang dijalankan '
    'saat pertama kali kontainer TimescaleDB dibuat. Skrip ini membuat ekstensi '
    'TimescaleDB, membuat seluruh tabel beserta indeks yang diperlukan, dan '
    'memasukkan data _demo_ berupa situs contoh dengan _API key_ untuk '
    'memudahkan pengembangan lokal.'
)

p('4.5.3 Integritas dan Keamanan Lapisan _Database_')
p(
    'Keamanan _database_ diterapkan melalui beberapa mekanisme yang saling '
    'melengkapi. _Password admin_ di-_hash_ menggunakan bcrypt sebelum '
    'disimpan sehingga tidak pernah disimpan dalam bentuk teks mentah. _API key_ '
    'agen menggunakan format `sk_live_` yang diikuti 24 karakter heksadesimal '
    'acak yang di-_generate_ menggunakan `os.urandom` dari pustaka standar '
    'Python. Relasi _foreign key_ menggunakan `CASCADE DELETE` sehingga '
    'penghapusan situs akan secara otomatis menghapus seluruh _log_ dan _history_ '
    'yang terkait. Koneksi _database_ menggunakan _connection pool_ untuk '
    'membatasi jumlah koneksi simultan dan mencegah kelebihan beban. '
    'Kredensial _database_ tidak pernah disimpan dalam kode sumber melainkan '
    'melalui variabel lingkungan `DATABASE_URL` yang dikonfigurasi melalui _file_ '
    '`.env`.'
)

# ── 4.6 ──────────────────────────────────────────────────────────────
empty()
p('4.6 Komunikasi API dan Keamanan Lapisan Aplikasi')
empty()

p(
    'Setelah matriks teletrafik berhasil diakuisisi, dianalisis menggunakan '
    'algoritma kecerdasan buatan, dan diarsipkan ke dalam basis data deret-waktu, '
    'tantangan arsitektural selanjutnya adalah bagaimana menyajikan informasi '
    'forensik tersebut kepada _Administrator_ Jaringan secara efisien dan aman. '
    'Dalam topologi platform pemantauan ini, antarmuka pengguna (_frontend_) '
    'dibangun menggunakan kerangka kerja SvelteKit, sementara pusat komputasi '
    '(_backend_) digerakkan oleh FastAPI. Karena kedua entitas ini beroperasi pada '
    'lingkungan virtual yang terisolasi, diperlukan sebuah mekanisme komunikasi '
    'standar pada Lapisan Aplikasi (OSI Layer 7) yang tangguh, serta lapisan '
    'keamanan pertahanan perimeter untuk mencegah terjadinya eksploitasi data '
    'telemetri oleh pihak yang tidak memiliki otorisasi.'
)

p('4.6.1 Komunikasi Data melalui RESTful API')
p(
    'Seluruh komunikasi antar komponen menggunakan arsitektur RESTful API '
    'dengan format JSON sebagai media pertukaran data. _Backend_ menyediakan '
    '_endpoint_ untuk berbagai keperluan mulai dari _health check_ server, _login_ '
    'admin yang mengembalikan JWT _token_ dalam HTTP-_only cookie_, dashboard '
    'yang menampilkan statistik lengkap seperti total _request_, jumlah diblokir, '
    '_traffic volume_ per lima menit, _top_ IP, dan _top endpoint_ yang diblokir.'
)
p(
    'Untuk keperluan analisis dan _auditing_, _backend_ menyediakan _endpoint_ '
    'history yang mendukung _pagination_ dan _filter_ berdasarkan rentang waktu '
    'dan tindakan, serta _endpoint_ export yang dapat menghasilkan _file_ CSV atau '
    'JSON dari seluruh data _log_. _Endpoint_ CRUD untuk manajemen situs '
    'memungkinkan admin menambah, melihat, dan menghapus situs yang '
    'dilindungi. _Endpoint_ khusus `GET /api/sites/config` digunakan oleh agen '
    'untuk mengambil konfigurasi _upstream_ URL berdasarkan _API key_ yang '
    'dikirimkan melalui _header_. _Endpoint_ deteksi utama '
    '`POST /api/v1/agent/ingest` menerima data _request_ dari agen dan '
    'mengembalikan keputusan berupa tindakan dan skor. Agen juga dapat '
    'mengirimkan metrik CPU, RAM, dan _throughput_ melalui _endpoint_ '
    '`POST /api/v1/agent/metrics`.'
)

p('4.6.2 Mekanisme Autentikasi dan Manajemen Sesi')
gambar('Gambar 4.10 Tampilan kode login/+page.server.ts')
p(
    'Sistem menerapkan dua mekanisme autentikasi yang berbeda untuk dua '
    'aktor yang berbeda. Untuk _admin_, digunakan JWT dengan algoritma HS256. '
    '_Admin_ melakukan _login_ melalui _endpoint_ `POST /api/login` dengan '
    'mengirimkan _username_ dan _password_. _Password_ diverifikasi menggunakan '
    'bcrypt. Jika autentikasi berhasil, _server_ mengembalikan JWT _token_ dalam '
    'bentuk HTTP-_only cookie_ yang berlaku selama 24 jam. _Middleware_ '
    '`verify_admin` pada sisi _backend_ akan mengekstrak _token_ dari _cookie_ '
    'atau _header_ `Authorization Bearer`, memverifikasi _signature_ menggunakan '
    '_secret key_, dan melekatkan _payload token_ ke setiap _request_ yang '
    'memerlukan autentikasi.'
)
p(
    'Untuk agen, digunakan _API key_ statis dengan format `sk_live_` yang '
    'diikuti 24 karakter heksadesimal acak. _API key_ ini di-_generate_ secara '
    'otomatis saat situs baru dibuat dan dapat diperoleh melalui dashboard. Agen '
    'mengirimkan _API key_ melalui _header_ `X-WAF-Agent-Key` pada setiap '
    'komunikasi dengan _backend_. _Middleware_ `verify_agent` memvalidasi _key_ '
    'tersebut terhadap tabel `sites` di _database_. Tidak ada mekanisme sesi atau '
    '_token expiry_ untuk agen karena _API key_ bersifat tetap hingga situs dihapus.'
)

p('4.6.3 Proteksi Rute melalui _Hooks_')
gambar('Gambar 4.11 Tampilan kode hooks.server.ts')
p(
    'SvelteKit _Hooks_ (`hooks.server.ts`) bertindak sebagai _gatekeeper_ yang '
    'mencegat setiap _request_ HTTP menuju halaman yang dilindungi. _Hook_ ini '
    'memverifikasi keberadaan dan validitas JWT _cookie_ sebelum mengizinkan '
    'akses. Apabila _token_ tidak valid atau kedaluwarsa, pengguna dialihkan '
    'kembali ke halaman _login_.'
)
p(
    'Seperti yang diilustrasikan pada Gambar 4.11, fungsi _server_ proksi '
    'internal ini akan mencegat setiap paket permintaan HTTP yang masuk dari '
    'klien menuju rute yang dilindungi, seperti halaman `/history`, `/modules`, '
    'atau `/usermgt`. Pada fase intersepsi ini, rutin komputasi akan membaca '
    '_header_ paket jaringan untuk mengekstrak keberadaan _cookie_ sesi. Apabila '
    '_cookie_ tersebut berhasil ditemukan, sistem akan memverifikasi integritas '
    'tanda tangan kriptografis dari token JWT di dalamnya. Jika struktur token '
    'terbukti valid dan masa berlakunya belum kedaluwarsa, permintaan akan '
    'diteruskan ke rute tujuan dan peramban klien akan menerima render elemen '
    'HTML untuk visualisasi dashboard. Sebaliknya, apabila sistem tidak '
    'mendeteksi adanya _cookie_ sesi, atau jika token yang diserahkan terindikasi '
    'telah dimanipulasi (_tampered_), fungsi _Hooks_ akan secara seketika menolak '
    'permintaan tersebut. Sistem kemudian membangkitkan kode status HTTP 303 '
    '(_See Other_), memaksa peramban klien untuk melakukan pengalihan rute lalu '
    'lintas (_traffic redirection_) kembali ke halaman masuk log (`/login`). '
    'Mekanisme intersepsi absolut ini menjamin bahwa seluruh data telemetri '
    'infrastruktur komunikasi Telkom Test House hanya dapat divisualisasikan '
    'oleh entitas jaringan yang memiliki tingkat otorisasi yang sah.'
)

# ── 4.7 ──────────────────────────────────────────────────────────────
empty()
p('4.7 Rancang Bangun _Dashboard_ untuk Visualisasi')
empty()

p(
    'Dashboard WAF dibangun menggunakan SvelteKit dengan antarmuka '
    '_single-page application_ yang terdiri dari _sidebar_ navigasi, area konten '
    'utama, dan _dark mode toggle_. _Sidebar_ menyediakan akses ke halaman '
    '_Dashboard_, _Sites_, _History_, _IP Bans_, _Modules_, dan _Users_. Seluruh '
    'halaman dilindungi oleh mekanisme autentikasi yang memeriksa JWT _token_ '
    'pada setiap _request_.'
)
p(
    'Halaman dashboard utama menampilkan ringkasan sistem dalam bentuk '
    'kartu metrik yang mencakup CPU, _throughput_, _packets per second_, total '
    '_request_, dan jumlah _request_ yang diblokir. Dashboard juga menampilkan '
    'grafik _traffic volume_ per lima menit menggunakan Chart.js, daftar _top_ IP, '
    '_top endpoint_ yang diblokir, serta daftar blokir terbaru. Data diperbarui '
    'setiap kali halaman dimuat melalui _server-side load function_ yang memanggil '
    '_endpoint_ API dashboard. Sidebar navigasi mendukung _collapsible mode_ '
    'untuk menghemat ruang layar dan _dark mode toggle_ yang memungkinkan '
    'pengguna beralih antara tema gelap dan terang.'
)

p('4.7.1 Tampilan _Login_')
gambar('Gambar 4.12 Tampilan login/')
p(
    'Fungsionalitas pertama yang akan dihadapi oleh setiap entitas jaringan '
    'yang mencoba mengakses platform pemantauan ini adalah antarmuka masuk '
    'log atau _Login_. Dalam arsitektur keamanan infrastruktur telekomunikasi '
    'skala perusahaan, halaman ini bukanlah sekadar antarmuka penyapa, '
    'melainkan sebuah representasi dari perimeter pertahanan fisik pada Lapisan '
    'Manajemen (_Management Plane_). Tujuannya sangat absolut, yakni mencegah '
    'segala bentuk upaya akses modifikasi konfigurasi jaringan maupun pembacaan '
    'log dari personel yang tidak memiliki otorisasi otentik. Antarmuka ini '
    'dirancang dengan mengedepankan prinsip minimalisme fungsional dan '
    'isolasi fokus, memusatkan atensi pengguna hanya pada sebuah kotak dialog '
    '(_dialog box_) yang memuat dua formulir isian esensial: identitas pengguna '
    '(_username_) dan kata sandi rahasia (_password_).'
)

p('4.7.2 Tampilan _Dashboard_ dan _Navigation Bar_')
gambar('Gambar 4.13 Tampilan dashboard dan navigation bar dark mode')
gambar('Gambar 4.14 Tampilan dashboard dan navigation bar light mode')
p(
    'Setelah sesi otorisasi berhasil dibangun melalui injeksi _Secure Cookie_, '
    'klien akan secara otomatis diarahkan menuju halaman _Dashboard_ utama. '
    'Ruang kendali ini merupakan padanan virtual dari sebuah _Network Operations '
    'Center_ (NOC), di mana seluruh parameter kesehatan operasional infrastruktur '
    'jaringan Telkom Test House diagregasi menjadi instrumen grafis yang sangat '
    'intuitif. Arsitektur antarmuka pada layar ini terbagi menjadi dua wilayah '
    'logis utama yang beroperasi secara independen: bilah navigasi persisten di '
    'sisi lateral kiri layar, dan kanvas pelaporan metrik dinamis di bagian tengah '
    'hingga ke sisi kanan. Bilah navigasi direkayasa menggunakan komponen '
    'Svelte yang terisolasi, mengusung arsitektur perutean di sisi klien '
    '(_client-side routing_). Mekanisme ini memungkinkan perpindahan antarmuka '
    'dari satu modul manajemen jaringan ke modul lainnya dapat dieksekusi murni '
    'melalui manipulasi DOM lokal, tanpa mengharuskan peramban klien untuk '
    'meminta kembali struktur dokumen HTML secara utuh kepada server pusat.'
)
p(
    'Sebagaimana diilustrasikan pada Gambar 4.13 dan 4.14, kanvas Dashboard '
    'menampilkan deretan kartu metrik utama (_Key Performance Indicators_) dan '
    'instrumen grafik linier berseri yang secara terus-menerus memantau denyut '
    'nadi teletrafik. Metrik-metrik telekomunikasi yang paling krusial — seperti '
    'laju transfer data transmisi dan penerimaan (_throughput_) dalam satuan '
    'Megabits per second (Mbps), tingkat kepadatan antrean kedatangan paket '
    'dalam wujud _Packet per Second_ (PPS), serta indikator utilisasi unit '
    'pemrosesan sentral (CPU) server — ditampilkan secara dominan pada baris '
    'teratas. Pembaruan asinkron ini memastikan bahwa setiap lonjakan anomali '
    'teletrafik atau serangan volumetrik, sekecil apa pun fluktuasi amplitudo '
    'sinyalnya, akan langsung terefleksikan pada lekukan grafik. Visualisasi tanpa '
    'jeda ini memberikan visibilitas situasional (_situational awareness_) yang '
    'absolut dan waktu respons yang maksimal bagi insinyur jaringan untuk '
    'menginisiasi protokol mitigasi serangan siber.'
)

p('4.7.3 Tampilan _User Management_')
gambar('Gambar 4.15 Tampilan usermgt/')
p(
    'Infrastruktur pemantauan berskala perusahaan mutlak memerlukan sebuah '
    'sistem pendelegasian wewenang yang terstruktur secara hierarkis guna '
    'mencegah terjadinya insiden eskalasi hak istimewa (_privilege escalation_), '
    'baik yang disebabkan oleh faktor kesalahan manusia maupun eksploitasi pihak '
    'internal (_insider threat_). Kebutuhan operasional manajerial ini difasilitasi '
    'sepenuhnya melalui sub-sistem Manajemen Pengguna yang dapat diakses '
    'melalui rute navigasi `/usermgt`. Halaman antarmuka ini menyediakan kanvas '
    'administratif terpusat bagi pimpinan operasi jaringan atau _Superadmin_ untuk '
    'mendaftarkan, memetakan, dan mencabut akses personel berwenang ke dalam '
    'entitas akun digital.'
)
p(
    'Berdasarkan struktur antarmuka pada Gambar 4.15, data disajikan dalam '
    'wujud tabel dinamis yang merender daftar identitas pengguna yang saat ini '
    'terdaftar di dalam basis data PostgreSQL. Setiap baris entitas pengguna tidak '
    'hanya menampilkan nama identitas, tetapi juga memuat lencana visual yang '
    'merepresentasikan tingkat peran administratif (_role_), seperti status sebagai '
    'pengguna standar (_User_) atau pengelola sistem (_Admin_). Melalui antarmuka '
    'ini, Administrator yang memiliki wewenang dapat melakukan serangkaian '
    'operasi pembentukan akun baru, pembaruan kata sandi, hingga penghapusan '
    'entitas (CRUD _operations_) melalui tombol-tombol aksi di sisi kanan setiap '
    'baris tabel. Setiap upaya manipulasi data pada modul ini dikawal secara ketat '
    'oleh mekanisme validasi di sisi klien (_client-side validation_). Setelah lolos '
    'validasi lokal, parameter modifikasi tersebut akan dienkapsulasi menjadi '
    'kueri mutasi menuju server, menjamin bahwa modifikasi arsitektur akses '
    'kendali Telkom Test House berjalan secara presisi dan tercatat dalam sistem '
    'audit pangkalan data.'
)

p('4.7.4 Tampilan _Sites_')
gambar('Gambar 4.16 Tampilan sites/')
p(
    'Halaman _Sites_ (`/sites`) menampilkan daftar situs yang dilindungi oleh '
    'WAF beserta konfigurasi masing-masing. Setiap entri situs menampilkan nama '
    'situs, alamat IP target, _upstream_ URL, dan _API key_ agen yang terdaftar. '
    'Admin dapat menambahkan situs baru melalui formulir yang tersedia dengan '
    'menentukan nama situs, target IP, dan _upstream_ URL. Sistem akan secara '
    'otomatis menghasilkan _API key_ unik untuk setiap situs baru menggunakan '
    'format `sk_live_` yang diikuti 24 karakter heksadesimal acak. Penghapusan '
    'situs akan menghentikan perlindungan WAF pada situs tersebut dan '
    'menghapus seluruh _log_ dan _history_ yang terkait melalui mekanisme '
    '_CASCADE DELETE_ pada basis data.'
)
p(
    'Berdasarkan struktur antarmuka pada Gambar 4.16, data disajikan dalam '
    'wujud tabel dinamis yang merender daftar situs yang saat ini terdaftar. '
    'Setiap baris entri situs menampilkan nama situs, alamat IP, _upstream_ URL, '
    'status, dan _API key_. Melalui antarmuka ini, Administrator dapat melakukan '
    'serangkaian operasi CRUD melalui tombol-tombol aksi di sisi kanan setiap '
    'baris tabel. Validasi data dilakukan di sisi klien sebelum dikirimkan ke server '
    'melalui _endpoint_ API yang sesuai.'
)

p('4.7.5 Tampilan _History_')
gambar('Gambar 4.17 Tampilan history/')
p(
    'Fungsi esensial dari sebuah _Intrusion Detection System_ tidak hanya diukur '
    'dari seberapa cepat sistem memberikan peringatan secara waktu nyata, '
    'melainkan pada kemampuannya untuk menyediakan material forensik siber '
    'pasca-insiden yang komprehensif. Kebutuhan investigasi historis dan '
    'penelusuran akar masalah (_Root Cause Analysis_) ini diakomodasi '
    'sepenuhnya melalui antarmuka Riwayat Pemantauan (_History Section_). '
    'Berbeda dengan Dashboard yang berfokus pada kondisi sesaat, halaman '
    'riwayat ini bertindak sebagai jendela penelusuran arsip menuju pangkalan '
    'data TimescaleDB. Modul ini memungkinkan analis keamanan untuk memutar '
    'waktu dan merekonstruksi ulang skenario insiden telekomunikasi yang telah '
    'terjadi dalam hitungan hari, minggu, hingga bulan sebelumnya.'
)
p(
    'Seperti yang ditunjukkan pada Gambar 4.17, data telemetri historis '
    'dipresentasikan dalam format tabular data berkapasitas besar. Mengingat '
    'infrastruktur jaringan menghasilkan ribuan rekaman parameter setiap jamnya, '
    'menyajikan seluruh baris data secara serentak ke dalam memori klien akan '
    'secara instan memicu kondisi penumpukan memori (_Memory Overflow_) yang '
    'menyebabkan peramban web berhenti merespons. Oleh karena itu, antarmuka '
    'ini secara arsitektural mengimplementasikan mekanisme paginasi asinkron '
    'tingkat lanjut. Paginasi ini secara cerdas membatasi perenderan visual, di '
    'mana peramban hanya akan meminta dan melukis sejumlah elemen matriks '
    '— mencakup stempel waktu yang presisi, alamat IP, metode HTTP, URI, '
    'tindakan (_allow_/_block_), skor anomali, dan lokasi geografis — pada jendela '
    'tampilan yang relevan dengan indeks halaman yang sedang diakses. Mekanisme '
    'ini menjamin stabilitas antarmuka pengguna tetap pada kondisi prima '
    'terlepas dari seberapa masif tumpukan data forensik yang sedang dianalisis.'
)

p('4.7.6 Tampilan _Modules_')
gambar('Gambar 4.18 Tampilan modules/')
p(
    'Pada arsitektur telekomunikasi yang berbasis pada _Network Function '
    'Virtualization_ (NFV), fleksibilitas dalam mengatur instrumen penyadapan '
    'merupakan keunggulan operasional yang paling utama. Platform ini '
    'memberikan fungsionalitas kendali adaptif terhadap bidang penyadapan data '
    'melalui antarmuka Modul (_Modules Section_). Halaman ini dirancang '
    'layaknya sebuah sakelar kendali distribusi kelistrikan, di mana Administrator '
    'dapat berinteraksi secara langsung dengan manajer modul pada layanan agen '
    'yang berada di gardu terdepan tanpa perlu mengakses sistem operasi server '
    'melalui protokol lapisan aplikasi terminal yang rumit (_Secure Shell_ / SSH).'
)
p(
    'Merujuk pada elemen visual di Gambar 4.18, antarmuka menyajikan panel '
    'kendali independen untuk memantau keadaan hidup atau mati (_active_/_inactive '
    'state_) dari instrumen ekstraksi log teletrafik dan modul deteksi yang '
    'tersedia. Setiap modul ditampilkan dengan indikator status: _active_ (hijau), '
    '_error_ (merah), atau _standby_ (kuning). Modul yang tersedia meliputi ML '
    '_detection_, _signature detection_, _bot detection_, _rate limiting_, dan _GeoIP '
    'lookup_. Apabila jaringan perusahaan sedang mengalami perubahan topologi '
    'atau membutuhkan penghematan alokasi _bandwidth_ server komputasi, '
    'antarmuka ini menyediakan tombol sakelar interaktif (_toggle switch_) untuk '
    'mengaktifkan atau menonaktifkan beban modul tertentu secara dinamis. '
    'Instruksi perubahan keadaan ini akan dikirimkan melintasi jaringan menuju '
    'agen untuk mengeksekusi rekonfigurasi asinkron. Kapabilitas _plug-and-play_ '
    'jarak jauh ini mengukuhkan platform Telkom Test House sebagai entitas '
    'perangkat lunak analitik yang sangat elastis dan tanggap terhadap perubahan '
    'lingkungan trafik operasional.'
)

p('4.7.7 Tampilan _IP Bans_')
gambar('Gambar 4.19 Tampilan ipbans/')
p(
    'Halaman _IP Bans_ (`/ipbans`) menyediakan antarmuka CRUD untuk '
    'mengelola daftar alamat IP yang masuk dalam _blacklist_ atau _whitelist_. '
    'Tabel menampilkan alamat IP, jenis daftar (_blacklist_/_whitelist_), alasan '
    'pemblokiran, pembuat entri, dan stempel waktu. Admin dapat menambahkan '
    'entri baru dengan menentukan alamat IP, jenis daftar, dan alasan. Entri yang '
    'sudah tidak diperlukan dapat dihapus, atau jenis daftarnya dapat diubah '
    '(misalnya dari _blacklist_ ke _whitelist_). Selain entri manual, halaman ini '
    'juga menampilkan IP yang ditandai secara otomatis oleh sistem karena '
    'memenuhi ambang deteksi tertentu, untuk ditinjau oleh admin sebelum '
    'ditambahkan ke _blacklist_ permanen.'
)
p(
    'Terdapat pula _endpoint_ khusus yang digunakan oleh agen untuk menjaga '
    'sinkronisasi: `GET /api/ipbans/check` untuk memeriksa status IP tertentu '
    'secara _real-time_, dan `POST /api/ipbans/sync` untuk mengambil seluruh '
    'daftar _ban_ yang aktif. Selain itu, _endpoint_ `GET /api/flagged` menyediakan '
    'tampilan IP yang ditandai mampu mengancam keamanan server dalam 24 jam '
    'terakhir untuk ditinjau oleh admin sebelum diputuskan untuk ditambahkan ke '
    '_blacklist_ secara permanen.'
)

p('4.7.8 Implementasi _Logout_')
gambar('Gambar 4.20 Tampilan kode logout/+page.server.ts')
p(
    'Siklus hidup operasional pada stasiun kerja pemantauan keamanan diakhiri '
    'secara prosedural melalui proses pemutusan sesi jaringan atau _Logout_. '
    'Fungsionalitas pengakhiran koneksi ini memegang peranan preventif yang '
    'sangat kritikal dalam disiplin pengamanan jaringan fisik. Sasaran utamanya '
    'adalah memastikan bahwa sesi transmisi kontrol HTTP — yang memuat token '
    'otorisasi kriptografis berlevel tinggi — tidak terbengkalai pada peramban web '
    'yang sedang aktif ketika insinyur jaringan meninggalkan stasiun kerjanya '
    '(_unattended terminal_). Meskipun secara implementasi visual antarmuka '
    'pengguna fitur ini sering kali hanya direpresentasikan oleh sebuah teks tebal '
    'atau tombol interaktif yang terselip pada ujung bawah bilah navigasi, proses '
    'eksekusi instruksional yang terjadi pada Lapisan Aplikasi di balik tombol '
    'tersebut bersifat destruktif absolut dan tidak dapat diretas kembali.'
)
p(
    'Ketika pemicu pemutusan sesi dieksekusi oleh Administrator, logika '
    'perutean SvelteKit secara seketika akan menginterupsi aktivitas di layar dan '
    'mengarahkan paket permintaan penghapusan menuju rute titik akhir `/logout` '
    'pada server. Menanggapi permintaan tersebut, lapisan proksi (_Hooks_) pada '
    'server akan mengeksekusi instruksi penghancuran memori yang secara '
    'eksplisit menghapus _Secure Cookie_ yang mengapsulasi JSON Web Token '
    '(JWT) dari peramban klien. Dengan musnahnya token sesi pengenal tersebut, '
    'seluruh struktur perutean antarmuka yang tadinya dapat diakses akan secara '
    'otomatis kembali dikunci oleh mekanisme penjaga gerbang. Peramban web '
    'kemudian dipaksa secara sistemik untuk melakukan purifikasi ruang memori '
    'dan membelokkan ulang lalu lintas tampilan (_force redirection_) kembali ke '
    'halaman masuk log awal. Skema pemutusan koneksi yang eksplisit, asinkron, '
    'dan menghancurkan status lokal (_state-destructive_) ini merupakan lapis '
    'pertahanan terakhir untuk memitigasi segala bentuk kerentanan pencurian '
    'sesi (_Session Hijacking_), menjamin bahwa infrastruktur anomali teletrafik '
    'perusahaan selalu berada di bawah perlindungan kriptografis yang tersekat '
    'dengan aman.'
)

# ── 4.8 ──────────────────────────────────────────────────────────────
empty()
p('4.8 Pengujian Sistem')
empty()

p(
    'Tahapan pengujian sistem merupakan fase kritis dalam siklus pengembangan '
    'perangkat lunak, di mana infrastruktur WAF yang telah dibangun harus '
    'divalidasi keandalannya di bawah tekanan kondisi lalu lintas yang menyerupai '
    'realitas operasional. Tujuan fundamental dari tahapan ini adalah untuk '
    'memastikan bahwa setiap komponen sistem — mulai dari agen, backend, mesin '
    'deteksi, hingga dashboard — berfungsi sesuai dengan spesifikasi yang telah '
    'ditetapkan serta mampu bertahan terhadap berbagai skenario serangan yang '
    'mungkin terjadi.'
)

p('4.8.1 Pengaturan Lingkungan Pengujian')
p(
    'Pengujian dilakukan pada lingkungan Docker lokal dengan konfigurasi '
    'yang identik dengan lingkungan produksi. TimescaleDB berjalan sebagai '
    'database utama, backend FastAPI dengan model LSTM dan _Isolation Forest_ '
    'yang sudah terlatih, agen berjalan sebagai _reverse proxy_, dan server tujuan '
    '_upstream_ yang menerima _request_ yang lolos pemeriksaan. _Tools_ pengujian '
    'meliputi `curl` untuk simulasi _request_ HTTP dan skrip Python untuk '
    'pengujian _payload_ serangan secara massal.'
)

p('4.8.2 Skenario Pengujian Agen')
p(
    'Pengujian agen mencakup beberapa skenario untuk memvalidasi seluruh '
    'fungsionalitasnya. Skenario pertama adalah _auto-registrasi_ agen dengan '
    '_bootstrap key_ memastikan bahwa agen dapat mendaftarkan dirinya ke '
    'backend dan mendapatkan _API key_ tanpa intervensi admin. Skenario kedua '
    'adalah proksi _request_ normal yang seharusnya lolos ke _upstream_ tanpa '
    'hambatan. Skenario ketiga adalah proksi _request_ berbahaya yang seharusnya '
    'diblokir dan menerima halaman 403. Skenario keempat adalah _fallback '
    'detection_ saat backend tidak terjangkau, memastikan agen tetap dapat '
    'memblokir serangan sederhana secara mandiri. Skenario kelima adalah '
    'sinkronisasi IP _ban_ dan penerapan aturan `iptables` pada level kernel.'
)

p('4.8.3 Simulasi Serangan dan Validasi Tahapan Deteksi ML')
p(
    'Pengujian terhadap algoritma deteksi dilakukan dengan menjalankan skrip '
    'simulasi serangan yang terdiri dari 19 skenario pengujian terhadap WAF yang '
    'berjalan di lingkungan _staging_. Skenario pengujian mencakup lalu lintas '
    'normal (5 skenario), _SQL injection_ (4 skenario), XSS (3 skenario), _path '
    'traversal_ (2 skenario), _command injection_ (3 skenario), serta akses '
    'langsung ke server tanpa melalui WAF (2 skenario).'
)
p(
    'Hasil pengujian menunjukkan bahwa seluruh 19 skenario berhasil melewati '
    'pengujian (19 PASS, 0 FAIL). Lalu lintas normal diterima dengan kode status '
    'HTTP 200, sementara seluruh serangan berhasil diblokir dengan kode status '
    'HTTP 403. Akses langsung ke server tanpa melalui WAF menunjukkan bahwa '
    '_SQL injection_ yang seharusnya diblokir oleh WAF dapat lolos apabila tidak '
    'terdapat lapisan perlindungan, membuktikan efektivitas platform.'
)
p(
    'Selain pengujian fungsional, pengujian terhadap deteksi anomali berbasis '
    'ML dilakukan dengan mengirimkan _request_ HTTP sintetis yang mengandung '
    '_payload_ berbahaya ke _endpoint_ `/api/v1/agent/ingest`. Vektor laten yang '
    'dihasilkan oleh _encoder_ LSTM _Autoencoder_ dari _payload_ mencurigakan '
    'menunjukkan deviasi yang signifikan dari representasi trafik normal. Model '
    '_Isolation Forest_ mengklasifikasikan vektor tersebut sebagai anomali (kelas '
    '`-1`) dengan tingkat keyakinan yang tinggi.'
)

p('4.8.4 Validasi Integrasi ke _Management Plane_')
p(
    'Tahapan pengujian final difokuskan pada validasi integrasi hulu ke hilir, '
    'khususnya pada bagaimana hasil komputasi anomali dari lapisan backend '
    'direpresentasikan pada dashboard manajemen. Pengujian ini memastikan '
    'bahwa data dari _endpoint_ `GET /api/dashboard` dapat dimuat dan '
    'ditampilkan dengan benar oleh _frontend_ SvelteKit. Setelah _request_ '
    'dikirimkan melalui agen dan dianalisis oleh backend, data _log_ yang '
    'tersimpan di TimescaleDB harus dapat diakses melalui _endpoint_ dashboard '
    'yang menampilkan statistik seperti total _request_, jumlah yang diblokir, '
    'grafik _traffic volume_ per lima menit, daftar _top_ IP, serta _recent blocks_. '
    'Seluruh data ini ditampilkan dalam bentuk grafik Chart.js yang responsif dan '
    'kartu metrik yang informatif.'
)
p(
    'Berkat penerapan komunikasi RESTful API dengan format JSON yang '
    'ringan serta penggunaan _server-side load functions_ pada SvelteKit, '
    'dashboard terbukti mampu memvisualisasikan data _traffic_ tanpa adanya '
    'keterlambatan yang berarti. Selain dashboard utama, diuji pula halaman '
    '_History_ yang menampilkan _pagination_ dan _filter_ berdasarkan rentang '
    'waktu dan tindakan, halaman _Sites_ dengan fungsionalitas CRUD, halaman '
    '_IP Bans_ yang memungkinkan admin menambah dan mengelola daftar '
    '_blacklist_ serta _whitelist_, dan halaman _Modules_ yang menampilkan status '
    'terkini dari seluruh modul deteksi yang berjalan.'
)

# ── 4.9 ──────────────────────────────────────────────────────────────
empty()
p('4.9 Evaluasi Sistem')
empty()

p(
    'Tahapan evaluasi sistem merupakan kulminasi dari seluruh rangkaian '
    'perancangan, implementasi, dan pengujian arsitektur WAF. Pada fase ini, '
    'kinerja platform dianalisis tidak hanya dari segi kemampuan fungsional, '
    'melainkan ditinjau secara komprehensif dari perspektif rekayasa perangkat '
    'lunak yang mencakup kinerja arsitektur, akurasi deteksi _machine learning_, '
    'serta keterbatasan dan peluang pengembangan ke depan.'
)

p('4.9.1 Kinerja Arsitektur')
gambar('Gambar 4.21 Diagram alur pemrosesan deteksi')
p(
    'Arsitektur _microservices_ yang memisahkan agen sebagai _reverse proxy_, '
    'backend untuk inferensi ML, frontend untuk dashboard, dan TimescaleDB '
    'sebagai basis data memberikan beberapa keunggulan arsitektural yang '
    'terukur. Pemisahan tanggung jawab ini memungkinkan setiap komponen '
    'dikembangkan, diuji, dan diskalakan secara independen. Agen yang ringan '
    'mampu memproses _request_ HTTP dengan latensi rendah karena hanya '
    'bertanggung jawab mengirim data ke backend dan menunggu keputusan, '
    'sementara seluruh komputasi berat ditangani oleh backend. Apabila beban '
    'inferensi ML meningkat, backend dapat diskalakan secara horizontal tanpa '
    'mempengaruhi kinerja agen yang tersebar di berbagai lokasi.'
)
p(
    'Mekanisme toleransi kesalahan menjadi nilai tambah yang signifikan. '
    'Ketika backend mengalami kegagalan atau tidak dapat dijangkau, agen secara '
    'otomatis beralih ke mode _fallback detection_ yang menjalankan aturan '
    '_regex_ sederhana secara lokal. Hal ini memastikan bahwa perlindungan dasar '
    'terhadap serangan umum tetap berjalan meskipun dalam kondisi degradasi '
    'layanan. Cache IP _blacklist_ dan _whitelist_ yang disimpan dalam memori agen '
    'dan disinkronkan secara periodik dengan backend memastikan bahwa '
    'penegakan kebijakan akses tetap berlangsung di level kernel melalui '
    '`iptables` walaupun koneksi ke backend terputus. Dari segi keamanan '
    'arsitektur, pendekatan ini memberikan isolasi yang kuat: _upstream_ server '
    'tidak pernah terekspos langsung ke publik karena seluruh lalu lintas masuk '
    'melalui agen terlebih dahulu. Komunikasi antar layanan berlangsung dalam '
    'jaringan internal Docker _bridge_ yang terisolasi dari jaringan luar. Hanya '
    'port 80 Nginx yang dibuka ke _host_ sebagai _single entry point_, sehingga '
    'permukaan serangan (_attack surface_) dapat diminimalkan secara signifikan.'
)

p('4.9.2 Kinerja Deteksi ML')
p(
    'Kombinasi LSTM _autoencoder_ dan _Isolation Forest_ memberikan dua '
    'keunggulan utama dalam deteksi anomali. Pertama, pendekatan _unsupervised '
    'learning_ tidak memerlukan data serangan berlabel untuk pelatihan sehingga '
    'memudahkan proses _training_. Kedua, representasi laten yang dihasilkan '
    '_autoencoder_ mereduksi dimensi input yang tinggi berupa sekuens token '
    'menjadi vektor padat 64 dimensi yang lebih mudah dipisahkan oleh '
    '_classifier_. Sistem deteksi berbasis anomali memiliki keunggulan dalam '
    'mendeteksi serangan yang belum pernah terlihat sebelumnya (_zero-day_) '
    'karena tidak bergantung pada _database signature_. Sistem juga dapat '
    'menangkap variasi serangan yang tidak persis sama dengan pola yang dikenal. '
    '_False positive rate_ dapat diatur melalui penyesuaian _threshold_ skor. '
    'Namun demikian, pendekatan ini juga memiliki beberapa keterbatasan seperti '
    'memerlukan data _training_ yang representatif, rentan terhadap _concept drift_ '
    'jika pola lalu lintas berubah secara signifikan, dan tidak memberikan '
    'informasi spesifik tentang jenis serangan yang terdeteksi.'
)

p('4.9.3 Keterbatasan dan Peluang Pengembangan')
p(
    'Sistem yang dikembangkan memiliki beberapa keterbatasan yang dapat '
    'menjadi peluang pengembangan di masa mendatang. Keterbatasan pertama '
    'terletak pada sifat platform yang saat ini hanya menganalisis _request_ HTTP '
    'secara individual tanpa konteks sesi pengguna. Pengembangan ke depan dapat '
    'mengintegrasikan analisis sesi untuk mendeteksi serangan yang tersebar '
    'dalam beberapa _request_ seperti _slow HTTP attack_ atau _credential stuffing_ '
    'yang memanfaatkan banyak percobaan _login_ dalam periode waktu tertentu.'
)
p(
    'Keterbatasan kedua adalah model ML bersifat statis setelah pelatihan '
    'awal. Sistem memerlukan mekanisme _retraining_ berkala untuk menyesuaikan '
    'dengan perubahan pola lalu lintas yang sah seiring waktu, yang dikenal '
    'dengan istilah _concept drift_. Salah satu pendekatan yang dapat diterapkan '
    'adalah _active learning_ di mana _feedback_ dari administrator digunakan '
    'untuk memperbaiki model secara berkelanjutan tanpa memerlukan pelatihan '
    'ulang penuh dari awal.'
)
p(
    'Keterbatasan ketiga adalah mesin deteksi saat ini hanya menganalisis URI '
    'dan _header_ HTTP tanpa memeriksa _body request_. Pengembangan ke depan '
    'dapat menambahkan analisis _payload_ POST untuk mendeteksi serangan yang '
    'disisipkan dalam data JSON, XML, atau _form data_. Selain itu, modul '
    'NetFlow _sensor_ dan integrasi Suricata yang tercantum dalam halaman '
    '_Modules_ masih dalam status _standby_ dan dapat diaktifkan untuk menambah '
    'dimensi deteksi berbasis jaringan yang lebih komprehensif.'
)

# ── 4.10 ─────────────────────────────────────────────────────────────
empty()
p('4.10 Fitur IP _Blacklist_, _Whitelist_, dan Halaman Blokir')
empty()

p(
    'Fitur IP _blacklist_ dan _whitelist_ memungkinkan admin untuk secara '
    'manual menentukan daftar alamat IP yang harus diblokir atau diizinkan untuk '
    'mengakses situs yang dilindungi. Fitur ini melengkapi deteksi otomatis '
    'berbasis ML dan _signature_ dengan memberikan kontrol manual langsung '
    'kepada admin. Admin dapat menambahkan IP ke _blacklist_ untuk memblokir '
    'akses dari sumber yang diketahui berbahaya atau menambahkan IP ke '
    '_whitelist_ untuk memastikan akses dari sumber terpercaya seperti _crawler_ '
    'internal atau alat _monitoring_ tidak terhalang.'
)
p(
    'Fitur ini dipisahkan menjadi sub-bab tersendiri karena implementasinya '
    'bersifat _end-to-end_ dan mencakup seluruh lapisan sistem. Pada lapisan '
    'database, terdapat tabel `ip_bans` dengan skema yang mencatat alamat IP, '
    'jenis daftar, alasan, dan pembuat entri. Pada lapisan backend, terdapat '
    'RESTful API lengkap untuk operasi CRUD serta _endpoint_ khusus untuk agen. '
    'Pada lapisan agen, terdapat _in-memory cache_, sinkronisasi periodik, dan '
    'integrasi `iptables`. Pada lapisan frontend, terdapat halaman _IP Bans_ untuk '
    'manajemen melalui dashboard. Cakupan multi-layer ini tidak akan terwakili '
    'secara memadai jika dimasukkan ke dalam sub-bab Rancang Bangun Dashboard '
    'yang hanya berfokus pada visualisasi frontend.'
)

p('4.10.1 Arsitektur dan Basis Data IP _Ban_')
p(
    'Tabel `ip_bans` menyimpan entri _blacklist_ dan _whitelist_ dengan skema '
    'yang mencakup `id` UUID sebagai _primary key_, kolom `ip` dengan '
    '_constraint_ `UNIQUE` yang memastikan satu alamat IP hanya memiliki satu '
    'entri, kolom `list` dengan _constraint_ `CHECK` yang membatasi nilai hanya '
    '_blacklist_ atau _whitelist_, kolom `reason` untuk mencatat alasan '
    'pemblokiran, kolom `created_by` untuk mencatat siapa yang membuat entri, '
    'dan kolom `created_at` untuk _timestamp_ pembuatan.'
)

p('4.10.2 API Manajemen IP _Ban_')
p(
    'Backend menyediakan RESTful API yang lengkap untuk manajemen IP '
    '_ban_. Admin dapat menampilkan daftar IP _ban_ dengan _filter_ berdasarkan '
    'jenis daftar, menambah entri baru dengan menentukan IP dan jenis daftar, '
    'menghapus entri yang sudah tidak diperlukan, serta mengubah entri yang ada '
    '— misalnya _toggle_ dari _blacklist_ ke _whitelist_. _Endpoint_ POST dapat '
    'diakses oleh admin maupun agen untuk mendukung skenario _auto-ban_ ketika '
    'agen mendeteksi serangan berulang.'
)
p(
    'Terdapat pula _endpoint_ khusus yang digunakan oleh agen untuk menjaga '
    'sinkronisasi. _Endpoint_ `GET /api/ipbans/check` digunakan agen untuk '
    'memeriksa status IP tertentu secara _real-time_. _Endpoint_ '
    '`POST /api/ipbans/sync` digunakan agen untuk mengambil seluruh daftar '
    '_ban_ yang aktif. Selain itu, _endpoint_ `GET /api/flagged` menyediakan '
    'tampilan IP yang ditandai mampu mengancam keamanan server dalam 24 jam '
    'terakhir untuk ditinjau oleh admin sebelum diputuskan untuk ditambahkan ke '
    '_blacklist_ secara permanen.'
)

p('4.10.3 Sinkronisasi `iptables`')
p(
    'Agen WAF menyinkronkan daftar IP _ban_ dari backend setiap 15 detik '
    'melalui _endpoint_ `POST /api/ipbans/sync`. Setelah menerima daftar terbaru, '
    'agen memperbarui _cache in-memory_ yang dibagi menjadi dua set, yaitu '
    '`_banned_ips` untuk IP yang diblokir dan `_whitelisted_ips` untuk IP yang '
    'diizinkan. Jika `iptables` tersedia pada sistem, agen juga memperbarui '
    'aturan _firewall_ pada _chain_ khusus bernama `WAF_AGENT`. IP yang masuk '
    '_blacklist_ diberi target `DROP` sementara IP _whitelist_ diberi target '
    '`ACCEPT`. Pengecekan IP _ban_ dilakukan di awal setiap _request_ sebelum '
    'dikirim ke backend, sehingga IP yang sudah diblokir langsung ditolak tanpa '
    'menghabiskan sumber daya backend untuk analisis. IP _whitelist_ juga '
    'langsung diteruskan ke _upstream_ tanpa melalui proses deteksi backend, '
    'yang bermanfaat untuk IP _crawler_ internal atau alat _monitoring_. '
    'Mekanisme _kernel-level_ ini memastikan bahwa penegakan IP _ban_ tetap '
    'berjalan meskipun backend sedang tidak tersedia.'
)

p('4.10.4 Halaman Blokir HTML (_Block Page_)')
gambar('Gambar 4.22 Tampilan halaman dummy website dengan IP whitelist')
gambar('Gambar 4.23 Tampilan halaman dummy website dengan IP blacklist')
p(
    'Ketika _request_ diblokir oleh salah satu komponen deteksi — baik ML, '
    '_signature_, _rate limiter_, maupun IP _blacklist_ — agen mengembalikan '
    'halaman blokir HTML yang dirancang dengan tampilan modern dan '
    'informatif. Halaman ini menampilkan ikon _shield_ sebagai simbol keamanan, '
    'judul "Access Denied" yang menjelaskan bahwa _request_ telah diblokir oleh '
    '_Web Application Firewall_, instruksi untuk menghubungi administrator jika '
    'pengguna yakin ini adalah kesalahan, serta alamat IP pengguna yang diblokir '
    'untuk referensi. Halaman menggunakan skema warna gelap dengan _card style_ '
    'yang konsisten dengan tampilan dashboard untuk memberikan pengalaman '
    'visual yang seragam.'
)

# ── SAVE ─────────────────────────────────────────────────────────────
output_path = '/home/ben/nadash/Revisi_BAB_IV_Pembahasan.docx'
doc.save(output_path)
print(f'Document saved to {output_path}')
