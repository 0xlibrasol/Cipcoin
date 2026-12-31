# Cipcoin

| Bahasa | Language |
| --- | --- |
| [Bahasa Indonesia](#bahasa-indonesia) | [English](#english) |

---

## Bahasa Indonesia

### Ringkasan

Cipcoin adalah blockchain **Layer-1 berbasis Proof-of-Work (PoW)**. Repositori ini berisi implementasi node, dompet, dan alat RPC untuk menjalankan serta berinteraksi dengan jaringan Cipcoin.

### Spesifikasi jaringan utama

| Parameter | Nilai |
| --- | --- |
| Jenis jaringan | Mainnet |
| Mekanisme konsensus | Proof-of-Work (PoW) |
| Port P2P bawaan | `9333` |
| Awalan Bech32 | `cip1` |
| HRP Bech32 | `cip` |
| Seed node utama | `191.222.39.230:9333` |
| Penjelajah blok publik | [Public Block Explorer](http://191.222.39.230:8080) |

Cipcoin menggunakan target kesulitan PoW yang dapat menyesuaikan dan interval target dua minggu, dengan interval blok yang ditargetkan sekitar 60 detik.

### Clone repositori

```bash
git clone https://github.com/0xlibrasol/Cipcoin.git
cd Cipcoin
```

### Build dari source

Pada Linux/Debian atau Ubuntu:

```bash
sudo apt update
sudo apt install build-essential cmake python3 libboost-dev libsqlite3-dev
```

Konfigurasi dan build:

```bash
cmake -B build \
  -DENABLE_IPC=OFF \
  -DWITH_ZMQ=OFF \
  -DBUILD_GUI=OFF \
  -DBUILD_TESTS=OFF
cmake --build build -j"$(nproc)"
```

Lihat [doc/build-unix.md](doc/build-unix.md) untuk dependensi dan platform lain. Pada build source saat ini, binary daemon bernama `build/bin/bitcoind`, sedangkan binary CLI bernama `build/bin/cipcoin-cli`.

### Menjalankan node

Gunakan direktori data terpisah:

```bash
mkdir -p "$HOME/.cipcoin"
./build/bin/bitcoind \
  -datadir="$HOME/.cipcoin" \
  -addnode=191.222.39.230:9333 \
  -daemon
```

Opsi `-addnode` menjadikan seed node utama sebagai peer bawaan untuk sinkronisasi awal. Node juga dapat mendengarkan P2P pada port bawaan `9333`:

```bash
./build/bin/bitcoind -datadir="$HOME/.cipcoin" -port=9333 -daemon
```

Periksa status node:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getblockchaininfo
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getpeerinfo
```

Hentikan node:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" stop
```

Jika binary hasil instalasi memakai nama Cipcoin, ganti `./build/bin/bitcoind` dan `./build/bin/cipcoin-cli` dengan `cipcoind` dan `cipcoin-cli`.

### Membuat alamat dompet

Buat wallet dan alamat penerima Bech32:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" createwallet "dompet-cipcoin"
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" -rpcwallet="dompet-cipcoin" \
  getnewaddress "" bech32
```

Alamat segwit yang dihasilkan pada jaringan ini berawalan `cip1`. Salin dan gunakan alamat tersebut sebagai tujuan penerimaan. Simpan cadangan wallet secara aman:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" -rpcwallet="dompet-cipcoin" \
  backupwallet "$HOME/cipcoin-wallet.backup"
```

Jangan membagikan file wallet, seed, atau kata sandi. Jangan mengekspos RPC ke internet.

### Mining blok

Cipcoin mendukung mining PoW melalui antarmuka template blok dan miner eksternal. Setelah node tersinkronkan, periksa kondisi mining:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getmininginfo
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getblocktemplate '{"rules":[]}'
```

Konfigurasikan miner PoW Cipcoin agar:

1. Mengambil template dari RPC `getblocktemplate`.
2. Menyetel reward coinbase ke alamat `cip1...` milik wallet.
3. Melakukan pencarian nonce sesuai target kesulitan.
4. Mengirim blok valid melalui RPC `submitblock` atau `submitheader`.

Di jaringan pengujian atau regtest, mining blok untuk pengujian dapat dilakukan langsung dari RPC:

```bash
ADDRESS=$(./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" -rpcwallet="dompet-cipcoin" getnewaddress)
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" \
  -named generatetoaddress nblocks=1 address="$ADDRESS"
```

`generatetoaddress` biasanya digunakan untuk pengujian/regtest dan bukan mekanisme mining distribusi untuk mainnet.

---

## English

### Overview

Cipcoin is a **Layer-1 Proof-of-Work (PoW)** blockchain. This repository contains the node, wallet, and RPC tools for running and interacting with the Cipcoin network.

### Mainnet specifications

| Parameter | Value |
| --- | --- |
| Network | Mainnet |
| Consensus | Proof-of-Work (PoW) |
| Default P2P port | `9333` |
| Bech32 prefix | `cip1` |
| Bech32 HRP | `cip` |
| Main seed node | `191.222.39.230:9333` |
| Public Block Explorer | [http://191.222.39.230:8080](http://191.222.39.230:8080) |

Cipcoin uses adjustable PoW difficulty targets and a two-week target timespan, with an intended block interval of approximately 60 seconds.

### Clone the repository

```bash
git clone https://github.com/0xlibrasol/Cipcoin.git
cd Cipcoin
```

### Build from source

On Linux/Debian or Ubuntu:

```bash
sudo apt update
sudo apt install build-essential cmake python3 libboost-dev libsqlite3-dev
```

Configure and build:

```bash
cmake -B build \
  -DENABLE_IPC=OFF \
  -DWITH_ZMQ=OFF \
  -DBUILD_GUI=OFF \
  -DBUILD_TESTS=OFF
cmake --build build -j"$(nproc)"
```

See [doc/build-unix.md](doc/build-unix.md) for dependencies and instructions on other platforms. In the current source build, the daemon binary is `build/bin/bitcoind` and the CLI binary is `build/bin/cipcoin-cli`.

### Run a node

Use a dedicated data directory:

```bash
mkdir -p "$HOME/.cipcoin"
./build/bin/bitcoind \
  -datadir="$HOME/.cipcoin" \
  -addnode=191.222.39.230:9333 \
  -daemon
```

The `-addnode` option keeps the main seed node as a bootstrap peer. The node can also listen on the default P2P port `9333`:

```bash
./build/bin/bitcoind -datadir="$HOME/.cipcoin" -port=9333 -daemon
```

Check node status:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getblockchaininfo
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getpeerinfo
```

Stop the node:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" stop
```

For installed Cipcoin binaries, replace `./build/bin/bitcoind` and `./build/bin/cipcoin-cli` with `cipcoind` and `cipcoin-cli`.

### Create wallet addresses

Create a wallet and a Bech32 receiving address:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" createwallet "cipcoin-wallet"
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" -rpcwallet="cipcoin-wallet" \
  getnewaddress "" bech32
```

The resulting SegWit address on this network starts with `cip1`. Copy it to receive funds. Keep a secure wallet backup:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" -rpcwallet="cipcoin-wallet" \
  backupwallet "$HOME/cipcoin-wallet.backup"
```

Never share wallet files, seeds, or passwords. Do not expose RPC to the public internet.

### Mine blocks

Cipcoin supports PoW mining through block templates and an external miner. After the node has synchronized, inspect mining status:

```bash
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getmininginfo
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" getblocktemplate '{"rules":[]}'
```

Configure a Cipcoin PoW miner to:

1. Fetch a template with `getblocktemplate`.
2. Set the coinbase reward destination to a wallet `cip1...` address.
3. Search for a nonce that satisfies the current difficulty target.
4. Submit valid blocks using `submitblock` or `submitheader`.

On a test or regtest network, blocks can be generated directly through RPC for testing:

```bash
ADDRESS=$(./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" -rpcwallet="cipcoin-wallet" getnewaddress)
./build/bin/cipcoin-cli -datadir="$HOME/.cipcoin" \
  -named generatetoaddress nblocks=1 address="$ADDRESS"
```

`generatetoaddress` is primarily a testing/regtest convenience RPC and is not the distributed mainnet mining mechanism.

## Komponen / Components

- **`cipcoind` / `bitcoind`**: runs and validates the Cipcoin node.
- **`cipcoin-cli`**: sends RPC commands to a running node.
- **Wallet**: creates and protects private keys and receiving addresses.

## Lisensi / License

Cipcoin is released under the MIT license. See [COPYING](COPYING).
