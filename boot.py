# 最初に実行され、secrets.pyに定義されたネットワークに接続後、OTAアップデートをチェックします。

import time
import network
import machine
from machine import Pin # Pinクラスをインポート

# Pico W のオンボードLEDを設定 (GPIO 25)
LED_PIN = Pin('LED', Pin.OUT)
# LEDを初期状態ではオフにする
LED_PIN.value(0) 

# 秒間5回点滅 (周期200ms, ON/OFF 100ms)
BLINK_INTERVAL_MS = 100 

# LED点滅を制御するためのフラグ
is_blinking = False
blink_timer_start = 0

# LEDを点滅させる関数 (非同期で動作させるための準備)
def start_blink():
    global is_blinking, blink_timer_start
    is_blinking = True
    blink_timer_start = time.ticks_ms()
    print("LED Blinking Start (OTA in progress)...")
    
    # 最初の点灯
    LED_PIN.value(1)

# 点滅を停止し、LEDを消灯する関数
def stop_blink():
    global is_blinking
    is_blinking = False
    LED_PIN.value(0)
    print("LED Blinking Stop.")

# 処理の間に点滅を維持するための短いポーリング関数
def handle_blink():
    global blink_timer_start
    if is_blinking:
        if time.ticks_diff(time.ticks_ms(), blink_timer_start) >= BLINK_INTERVAL_MS:
            # 現在の状態を反転
            LED_PIN.value(not LED_PIN.value())
            blink_timer_start = time.ticks_ms()
            
# secrets.pyから設定を読み込みます
try:
    from secrets import WIFI_NETWORKS, GITHUB_USER, GITHUB_REPO, UPDATE_BRANCH
except ImportError:
    print("\n[ERROR] secrets.py not found or format incorrect.")
    print("Please create secrets.py with WIFI_NETWORKS, GITHUB_USER, etc.")
    # 致命的なエラー時は再起動前にLEDを点灯させ続ける
    LED_PIN.value(1)
    time.sleep(3)
    machine.reset() 

# Wi-Fi接続関数（配列を試行）
def do_connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    print('Attempting to connect to Wi-Fi...')

    for ssid, password in WIFI_NETWORKS:
        print(f"-> Trying {ssid}...")
        wlan.connect(ssid, password)
        
        # 接続待機
        max_wait = 10
        while max_wait > 0:
            status = wlan.status()
            if status == network.STAT_GOT_IP:
                print(f"SUCCESS! Connected to {ssid}.")
                print('IP address:', wlan.ifconfig()[0])
                
                # Wi-Fi接続成功時: 点滅はまだ開始しない
                return True
            if status == network.STAT_NO_AP_FOUND or status == network.STAT_WRONG_PASSWORD:
                print("Failed to connect to this network.")
                wlan.disconnect()
                break # 次のネットワークへ
            
            # Wi-Fi接続中は時間のかかる処理がないため、点滅の必要はない
            
            max_wait -= 1
            print('.', end='')
            time.sleep(1)

    print('\nAll Wi-Fi connections failed.')
    return False

# ----------------------------------------------------
# メイン処理
# ----------------------------------------------------

print("\n--- Pico W Boot Sequence Start ---")

# 1. Wi-Fi接続を試行
if do_connect():
    
    # 2. OTAアップデートのチェックと実行
    try:
        # urequestsとota_updaterモジュールは事前にPicoにインストールが必要です
        import urequests
        from ota_updater import OTAUpdater  

        # --- コールバック関数をOTAUpdaterに渡す ---
        ota = OTAUpdater(GITHUB_USER, GITHUB_REPO, UPDATE_BRANCH, 
                         blink_start_cb=start_blink, blink_stop_cb=stop_blink)
        
        print(f"\nChecking for update on branch: {UPDATE_BRANCH}...")
        
        if ota.check_for_updates():
            print("New update found! Downloading and installing...")
            
            # download_and_install_update内で点滅が開始/停止され、最終的に再起動される
            ota.download_and_install_update() 
            
            # 成功すると自動的に再起動されるため、この後のコードは実行されない
        else:
            print("No updates available.")
            
    except ImportError as e:
        print(f"\n[ERROR] Required module not found: {e}")
        print("Continuing with local 'main.py'...")
    except Exception as e:
        print(f"\n[ERROR] OTA check failed: {e}")
        print("Continuing with local 'main.py'...")
    
    # 3. boot.pyの実行が完了すると、main.pyが実行されます
    # OTAチェックが完了し、main.pyへ処理を移す直前にLEDを消灯
    stop_blink() # OTAUpdaterが呼ばれなかった(更新なし/ImportError)場合に確実に消灯させる
        
else:
    # 接続失敗時、OTAは実行せず local の main.py を実行
    print("\nOTA skipped due to no network connection.")

# 処理の終了（Wi-Fi接続失敗時はここで消灯）
stop_blink()
print("--- Boot Sequence Complete ---")
