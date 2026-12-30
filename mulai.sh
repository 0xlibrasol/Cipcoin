#!/bin/bash

./build/bin/bitcoind -daemon -fallbackfee=0.0001
sleep 5
./build/bin/bitcoin-cli createwallet "dompet_cipcoin"
ALAMAT=$(./build/bin/bitcoin-cli getnewaddress)
echo "Alamat Dompet Cipcoin Anda: $ALAMAT"
./build/bin/bitcoin-cli generatetoaddress 1 $ALAMAT
./build/bin/bitcoin-cli getbalance
