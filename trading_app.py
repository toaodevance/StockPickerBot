import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import asyncio
import threading
import os
from dotenv import load_dotenv
import pandas as pd
import pandas_ta as ta
from alpaca.data.live import StockDataStream
from alpaca.data import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
import datetime
from zoneinfo import ZoneInfo

class TradingBotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🚀 $200 Stock Picker Bot")
        self.root.geometry("900x700")
        self.root.configure(bg='#1e1e2e')
        
        load_dotenv()
        self.api_key = os.getenv('ALPACA_API_KEY')
        self.secret_key = os.getenv('ALPACA_SECRET_KEY')
        self.data_client = None
        self.stream = None
        self.recent_bars = {}
        
        self.setup_ui()
        self.check_api_keys()
    
    def setup_ui(self):
        title = tk.Label(self.root, text="💰 $200 Budget Stock Picker", 
                        font=('Arial', 20, 'bold'), fg='#00ff88', bg='#1e1e2e')
        title.pack(pady=20)
        
        self.api_status = tk.Label(self.root, text="❌ API Keys Missing", 
                                  font=('Arial', 12), fg='red', bg='#1e1e2e')
        self.api_status.pack(pady=5)
        
        input_frame = tk.Frame(self.root, bg='#1e1e2e')
        input_frame.pack(pady=20, padx=20, fill='x')
        
        tk.Label(input_frame, text="Enter Symbols:", font=('Arial', 12), 
                fg='white', bg='#1e1e2e').pack(anchor='w')
        
        self.symbols_entry = tk.Entry(input_frame, font=('Arial', 14), 
                                     bg='#2e2e42', fg='white', insertbackground='white')
        self.symbols_entry.insert(0, "INTC,AMD,F,BAC,PFE")
        self.symbols_entry.pack(pady=10, fill='x', ipady=10)
        
        btn_frame = tk.Frame(self.root, bg='#1e1e2e')
        btn_frame.pack(pady=10)
        
        self.scan_btn = tk.Button(btn_frame, text="🔍 SCAN STOCKS", font=('Arial', 14, 'bold'),
                                 bg='#00ff88', fg='black', command=self.scan_stocks,
                                 relief='flat', padx=30, pady=10)
        self.scan_btn.pack(side='left', padx=10)
        
        self.live_btn = tk.Button(btn_frame, text="📡 LIVE SIGNALS", font=('Arial', 14, 'bold'),
                                 bg='#ff6b6b', fg='white', command=self.toggle_live,
                                 relief='flat', padx=30, pady=10)
        self.live_btn.pack(side='left', padx=10)
        
        table_frame = tk.LabelFrame(self.root, text="📊 Stock Picks", font=('Arial', 12, 'bold'),
                                   fg='white', bg='#1e1e2e', padx=10, pady=10)
        table_frame.pack(pady=20, padx=20, fill='both', expand=True)
        
        columns = ('Symbol', 'Price', 'RSI', 'Shares', 'Cost', 'Signal')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=8)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
        
        self.tree.pack(fill='both', expand=True)
        
        log_frame = tk.LabelFrame(self.root, text="🔴 Live Signals", font=('Arial', 12, 'bold'),
                                 fg='white', bg='#1e1e2e', padx=10, pady=10)
        log_frame.pack(pady=10, padx=20, fill='both', expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, bg='#2e2e42', 
                                                 fg='#00ff88', font=('Consolas', 11))
        self.log_text.pack(fill='both', expand=True)
    
    def log(self, message):
        self.log_text.insert(tk.END, f"{datetime.datetime.now().strftime('%H:%M:%S')} | {message}\n")
        self.log_text.see(tk.END)
    
    def check_api_keys(self):
        if self.api_key and self.secret_key:
            try:
                self.data_client = StockHistoricalDataClient(self.api_key, self.secret_key)
                self.stream = StockDataStream(self.api_key, self.secret_key)
                self.api_status.config(text="✅ Connected (Paper Trading)", fg='green')
            except:
                self.api_status.config(text="❌ Invalid API Keys", fg='orange')
        else:
            self.api_status.config(text="❌ Add API Keys to .env file", fg='red')
    
    def scan_stocks(self):
        if not self.data_client:
            messagebox.showerror("Error", "Add valid API keys to .env file!")
            return
        
        symbols = [s.strip().upper() for s in self.symbols_entry.get().split(",") if s.strip()]
        if not symbols:
            messagebox.showwarning("Warning", "Enter symbols (e.g. INTC,AMD,F)")
            return
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        self.log("🔍 Scanning stocks...")
        self.scan_btn.config(state='disabled', text="SCANNING...")
        
        def run_scan():
            try:
                picks = self.get_stock_picks(symbols)
                self.root.after(0, lambda: self.display_picks(picks))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            finally:
                self.root.after(0, lambda: self.scan_btn.config(state='normal', text="🔍 SCAN STOCKS"))
        
        threading.Thread(target=run_scan, daemon=True).start()
    
    def get_stock_picks(self, symbols):
        request = StockBarsRequest(symbol_or_symbols=symbols, timeframe=TimeFrame.Day, limit=20)
        bars = self.data_client.get_stock_bars(request)
        df_all = bars.df.reset_index()
        picks = []
        
        budget = 200.0
        for sym, group in df_all.groupby('symbol'):
            closes = group['close']
            if len(closes) < 14: continue
            rsi = ta.rsi(closes, length=14).iloc[-1]
            sma = closes.tail(20).mean()
            price = closes.iloc[-1]
            
            shares = int(budget // price)
            if shares >= 1 and rsi < 35 and price > sma * 0.98:
                picks.append((sym, price, rsi, shares, shares*price, "🟢 BUY"))
        
        return sorted(picks, key=lambda x: x[2])[:5]
    
    def display_picks(self, picks):
        for pick in picks:
            self.tree.insert('', 'end', values=pick)
        self.log(f"✅ Found {len(picks)} picks under $200 budget")
    
    def toggle_live(self):
        if not self.stream:
            messagebox.showerror("Error", "Invalid API connection!")
            return
        
        if self.live_btn['text'] == "📡 LIVE SIGNALS":
            self.start_live()
        else:
            self.stop_live()
    
    def start_live(self):
        self.live_btn.config(text="🛑 STOP LIVE", bg='#ff4444')
        self.log("📡 LIVE SIGNALS STARTED")
        
        def run_stream():
            async def handle_bar(bar):
                await self.handle_live_signal(bar)
            
            self.stream.subscribe_bars(handle_bar)
            asyncio.run(self.stream._run_forever())
        
        threading.Thread(target=run_stream, daemon=True).start()
    
    async def handle_live_signal(self, bar):
        symbol = bar.symbol
        df = self.recent_bars.get(symbol, pd.DataFrame())
        df = pd.concat([df, pd.DataFrame([bar._raw])]).tail(50)
        self.recent_bars[symbol] = df
        
        if len(df) >= 20:
            df['rsi'] = ta.rsi(df['close'], length=14)
            df['sma20'] = ta.sma(df['close'], length=20)
            latest = df.iloc[-1]
            
            if latest['rsi'] < 30 and latest['close'] > latest['sma20']:
                price = latest['close']
                shares = int(200 // price)
                if shares >= 1:
                    signal = f"🚀 LIVE BUY {symbol}: RSI {latest['rsi']:.1f}, ${price:.2f}, {shares}sh"
                    self.root.after(0, lambda: self.log(signal))
    
    def stop_live(self):
        self.live_btn.config(text="📡 LIVE SIGNALS", bg='#ff6b6b')
        self.log("📴 Live signals stopped")

if __name__ == "__main__":
    root = tk.Tk()
    app = TradingBotApp(root)
    root.mainloop()
