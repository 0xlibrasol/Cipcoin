# Cipcoin (Jeep Point)

Cipcoin adalah proyek blockchain mandiri dengan koin Cipcoin (Jeep Point).
Repositori ini berisi perangkat lunak node untuk memvalidasi blockchain,
berkomunikasi dengan node lain, dan mengelola dompet.

## Komponen

- **`cipcoind`** menjalankan node Cipcoin. Node menyimpan dan memvalidasi
  blockchain serta menyediakan antarmuka RPC lokal.
- **`cipcoin-cli`** mengirim perintah ke node yang sedang berjalan, misalnya
  untuk memeriksa status blockchain atau mengelola dompet.

Alamat SegWit Bech32 di jaringan utama Cipcoin menggunakan human-readable
part `cip`, sehingga alamat jenis ini diawali dengan `cip1`. Format alamat
lain dapat memiliki awalan berbeda.

## Build dari source

Pada Linux, pasang dependensi build yang diperlukan (lihat
[panduan build Unix](doc/build-unix.md)), lalu jalankan:

```bash
cmake -B build -DENABLE_IPC=OFF -DWITH_ZMQ=OFF -DBUILD_GUI=OFF -DBUILD_TESTS=OFF
cmake --build build -j"$(nproc)"
```

Binary CLI hasil build tersedia sebagai `build/bin/cipcoin-cli`. Saat ini
target daemon pada build source masih menghasilkan `build/bin/bitcoind`;
binary distribusi Cipcoin menggunakan nama `cipcoind`.

## Menjalankan node

Gunakan direktori data khusus agar data Cipcoin terpisah dari direktori data
perangkat lunak blockchain lain. Perintah berikut menjalankan binary distribusi
`cipcoind` di latar belakang:

```bash
mkdir -p "$HOME/.cipcoin"
cipcoind -datadir="$HOME/.cipcoin" -daemon
```

Pada build dari source di repositori ini, jalankan daemon dengan nama output
build saat ini:

```bash
mkdir -p "$HOME/.cipcoin"
./build/bin/bitcoind -datadir="$HOME/.cipcoin" -daemon
```

Node membutuhkan koneksi ke peer Cipcoin untuk menemukan dan menyinkronkan
blockchain. Jika peer tidak ditemukan secara otomatis, berikan alamat peer
yang tepercaya saat menjalankan node, misalnya dengan opsi
`-addnode=IP:PORT`.

Periksa status node menggunakan CLI:

```bash
cipcoin-cli -datadir="$HOME/.cipcoin" getblockchaininfo
```

Untuk memakai wallet, buat wallet lalu minta alamat penerimaan:

```bash
cipcoin-cli -datadir="$HOME/.cipcoin" createwallet "dompet-cipcoin"
cipcoin-cli -datadir="$HOME/.cipcoin" getnewaddress
cipcoin-cli -datadir="$HOME/.cipcoin" getbalance
```

Hentikan node dengan perintah:

```bash
cipcoin-cli -datadir="$HOME/.cipcoin" stop
```

RPC pada contoh di atas digunakan melalui CLI lokal. Jangan mengekspos port RPC
ke jaringan publik atau membagikan kredensial maupun data wallet.

## Web wallet lokal

Web wallet responsif tersedia di folder `web-wallet/`. Jalankan dari root
repositori dengan Python 3:

```bash
python3 web-wallet/server.py
```

Buka `http://127.0.0.1:5000` di browser. Aplikasi membaca kredensial dari
`$HOME/.bitcoin/.cookie` dan menghubungi RPC node di `127.0.0.1:8332`.
Cookie hanya dibaca oleh server lokal dan tidak dikirim ke browser. Server web
hanya mendengarkan pada loopback; jangan mengubahnya agar dapat diakses dari
jaringan publik. Node Cipcoin harus berjalan dengan wallet yang dimuat.

## Lisensi

Cipcoin dirilis di bawah lisensi MIT. Lihat [COPYING](COPYING).
