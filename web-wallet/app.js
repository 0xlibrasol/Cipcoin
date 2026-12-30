"use strict";

const elements = {
  connectionNotice: document.querySelector("#connectionNotice"),
  networkName: document.querySelector("#networkName"),
  blockHeight: document.querySelector("#blockHeight"),
  blockHeaders: document.querySelector("#blockHeaders"),
  syncPercent: document.querySelector("#syncPercent"),
  syncProgress: document.querySelector("#syncProgress"),
  syncBar: document.querySelector("#syncBar"),
  trustedBalance: document.querySelector("#trustedBalance"),
  immatureBalance: document.querySelector("#immatureBalance"),
  availableBalance: document.querySelector("#availableBalance"),
  walletPickerLabel: document.querySelector("#walletPickerLabel"),
  walletSelect: document.querySelector("#walletSelect"),
  walletAddress: document.querySelector("#walletAddress"),
  walletMessage: document.querySelector("#walletMessage"),
  copyAddressButton: document.querySelector("#copyAddressButton"),
  newAddressButton: document.querySelector("#newAddressButton"),
  sendForm: document.querySelector("#sendForm"),
  destination: document.querySelector("#destination"),
  amount: document.querySelector("#amount"),
  sendMessage: document.querySelector("#sendMessage"),
  sendButton: document.querySelector("#sendButton"),
  transactionsList: document.querySelector("#transactionsList"),
  refreshButton: document.querySelector("#refreshButton"),
};

let selectedWallet = "";
let trustedBalance = null;
let loading = false;

function formatCip(value) {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return "—";
  return new Intl.NumberFormat("id-ID", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 8,
  }).format(amount);
}

function showNotice(message, type = "info") {
  elements.connectionNotice.textContent = message;
  elements.connectionNotice.className = `notice notice-${type}`;
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    cache: "no-store",
    ...options,
    headers: {
      ...(options.headers || {}),
      ...(options.method === "POST" ? { "Content-Type": "application/json" } : {}),
    },
  });
  let result;
  try {
    result = await response.json();
  } catch {
    throw new Error("Respons server tidak valid.");
  }
  if (!response.ok) {
    throw new Error(result.error || `Permintaan gagal (${response.status}).`);
  }
  return result;
}

function updateWalletOptions(wallets, requestedWallet) {
  const currentWallets = [...elements.walletSelect.options].map((option) => option.value);
  if (JSON.stringify(currentWallets) !== JSON.stringify(wallets)) {
    elements.walletSelect.replaceChildren();
    for (const wallet of wallets) {
      const option = document.createElement("option");
      option.value = wallet;
      option.textContent = wallet;
      elements.walletSelect.append(option);
    }
  }

  elements.walletPickerLabel.hidden = wallets.length < 2;
  if (requestedWallet && wallets.includes(requestedWallet)) {
    selectedWallet = requestedWallet;
  } else if (wallets.length === 1) {
    selectedWallet = wallets[0];
  } else if (!wallets.includes(selectedWallet)) {
    selectedWallet = "";
  }
  elements.walletSelect.value = selectedWallet;
}

function setWalletControls(enabled) {
  elements.newAddressButton.disabled = !enabled;
  elements.sendButton.disabled = !enabled;
  elements.walletSelect.disabled = loading;
}

function renderBlockchain(blockchain) {
  elements.networkName.textContent = blockchain.chain || "—";
  elements.blockHeight.textContent = Number(blockchain.blocks || 0).toLocaleString("id-ID");
  elements.blockHeaders.textContent = Number(blockchain.headers || 0).toLocaleString("id-ID");

  const progress = Number(blockchain.verificationprogress);
  const percent = Number.isFinite(progress) ? Math.min(100, Math.max(0, progress * 100)) : 0;
  elements.syncPercent.textContent = `${percent.toFixed(2)}%`;
  elements.syncBar.style.width = `${percent}%`;
  elements.syncProgress.setAttribute("aria-valuenow", percent.toFixed(2));
}

function renderTransactions(transactions) {
  elements.transactionsList.replaceChildren();
  if (!transactions.length) {
    const empty = document.createElement("li");
    empty.className = "empty-state";
    empty.textContent = "Belum ada transaksi di wallet ini.";
    elements.transactionsList.append(empty);
    return;
  }

  for (const transaction of transactions) {
    const item = document.createElement("li");
    item.className = "transaction";

    const mark = document.createElement("span");
    const amount = Number(transaction.amount || 0);
    mark.className = `transaction-mark ${amount < 0 ? "outgoing" : "incoming"}`;
    mark.textContent = amount < 0 ? "↗" : "↙";

    const details = document.createElement("div");
    details.className = "transaction-details";
    const title = document.createElement("strong");
    const category = transaction.category || "transaksi";
    title.textContent = category.charAt(0).toUpperCase() + category.slice(1);
    const subtitle = document.createElement("span");
    const timestamp = Number(transaction.time || transaction.timereceived);
    const date = Number.isFinite(timestamp)
      ? new Date(timestamp * 1000).toLocaleString("id-ID", {
        dateStyle: "medium",
        timeStyle: "short",
      })
      : "Waktu tidak tersedia";
    subtitle.textContent = transaction.address
      ? `${date} · ${transaction.address}`
      : date;
    details.append(title, subtitle);

    const value = document.createElement("strong");
    value.className = `transaction-amount ${amount < 0 ? "negative" : "positive"}`;
    value.textContent = `${amount > 0 ? "+" : ""}${formatCip(amount)} CIP`;
    item.append(mark, details, value);
    elements.transactionsList.append(item);
  }
}

function clearWalletData(message) {
  trustedBalance = null;
  elements.trustedBalance.textContent = "—";
  elements.immatureBalance.textContent = "—";
  elements.availableBalance.textContent = "— CIP";
  elements.walletAddress.textContent = "Belum ada alamat cip1";
  elements.walletMessage.textContent = message;
  elements.copyAddressButton.disabled = true;
  setWalletControls(false);
  renderTransactions([]);
}

async function loadDashboard() {
  if (loading) return;
  loading = true;
  elements.refreshButton.disabled = true;
  elements.walletSelect.disabled = true;
  try {
    const query = selectedWallet ? `?wallet=${encodeURIComponent(selectedWallet)}` : "";
    const data = await requestJson(`/api/dashboard${query}`);
    renderBlockchain(data.blockchain);
    updateWalletOptions(data.wallets || [], data.selected_wallet);

    if (!data.wallet_available) {
      clearWalletData(data.wallet_error || "Wallet tidak tersedia.");
      showNotice("Node Cipcoin terhubung. Wallet belum siap.", "warning");
      return;
    }
    if (data.wallet_error) {
      clearWalletData(data.wallet_error);
      showNotice(`Node terhubung, tetapi wallet bermasalah: ${data.wallet_error}`, "warning");
      return;
    }

    const balances = data.balances?.mine || {};
    trustedBalance = Number(balances.trusted || 0);
    elements.trustedBalance.textContent = formatCip(trustedBalance);
    elements.immatureBalance.textContent = formatCip(balances.immature || 0);
    elements.availableBalance.textContent = `${formatCip(trustedBalance)} CIP`;
    elements.walletAddress.textContent = data.address || "Belum ada alamat cip1";
    elements.walletMessage.textContent = data.address
      ? "Gunakan alamat ini untuk menerima CIP."
      : "Belum ada alamat cip1. Buat alamat baru untuk mulai menerima CIP.";
    elements.copyAddressButton.disabled = !data.address;
    setWalletControls(true);
    renderTransactions(data.transactions || []);
    showNotice("Data jaringan dan wallet diperbarui.", "success");
  } catch (error) {
    clearWalletData("Tidak dapat memuat data wallet.");
    showNotice(error.message, "error");
  } finally {
    loading = false;
    elements.refreshButton.disabled = false;
    elements.walletSelect.disabled = false;
  }
}

elements.walletSelect.addEventListener("change", () => {
  selectedWallet = elements.walletSelect.value;
  loadDashboard();
});

elements.refreshButton.addEventListener("click", loadDashboard);

elements.copyAddressButton.addEventListener("click", async () => {
  const address = elements.walletAddress.textContent;
  if (!address || !address.toLowerCase().startsWith("cip1")) return;
  try {
    await navigator.clipboard.writeText(address);
    elements.walletMessage.textContent = "Alamat berhasil disalin.";
  } catch {
    elements.walletMessage.textContent = "Gagal menyalin alamat. Silakan salin manual.";
  }
});

elements.newAddressButton.addEventListener("click", async () => {
  if (!selectedWallet) return;
  elements.newAddressButton.disabled = true;
  elements.walletMessage.textContent = "Membuat alamat baru...";
  try {
    const result = await requestJson("/api/address", {
      method: "POST",
      body: JSON.stringify({ wallet: selectedWallet }),
    });
    elements.walletAddress.textContent = result.address;
    elements.copyAddressButton.disabled = false;
    elements.walletMessage.textContent = "Alamat cip1 baru berhasil dibuat.";
  } catch (error) {
    elements.walletMessage.textContent = error.message;
  } finally {
    elements.newAddressButton.disabled = false;
  }
});

elements.sendForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedWallet) return;

  const address = elements.destination.value.trim();
  const amount = elements.amount.value;
  if (!window.confirm(`Kirim ${amount} CIP ke alamat ${address}?`)) return;

  elements.sendButton.disabled = true;
  elements.sendMessage.textContent = "Memproses transaksi...";
  elements.sendMessage.className = "form-message";
  try {
    const result = await requestJson("/api/send", {
      method: "POST",
      body: JSON.stringify({ wallet: selectedWallet, address, amount }),
    });
    elements.sendMessage.textContent = `Transaksi dikirim. TXID: ${result.txid}`;
    elements.sendMessage.className = "form-message form-success";
    elements.sendForm.reset();
    await loadDashboard();
  } catch (error) {
    elements.sendMessage.textContent = error.message;
    elements.sendMessage.className = "form-message form-error";
  } finally {
    elements.sendButton.disabled = !selectedWallet || trustedBalance === null;
  }
});

loadDashboard();
window.setInterval(loadDashboard, 15000);
