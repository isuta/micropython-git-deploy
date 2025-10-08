# boot.py
# 最初に実行され、secrets.pyに定義されたネットワークに接続後、OTAアップデートをチェックします。

import time
import network
import machine

# secrets.pyから設定を読み込みます
try:
    from secrets import WIFI_NETWORKS, GITHUB_USER, GITHUB_REPO, UPDATE_BRANCH
except ImportError:
    print("\n[ERROR] secrets.py not found or format incorrect.")
    print("Please create secrets.py with WIFI_NETWORKS, GITHUB_USER, etc.")
    machine.reset() # 致命的なエラーとして再起動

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
                return True
            if status == network.STAT_NO_AP_FOUND or status == network.STAT_WRONG_PASSWORD:
                print("Failed to connect to this network.")
                wlan.disconnect()
                break # 次のネットワークへ
            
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

        ota = OTAUpdater(GITHUB_USER, GITHUB_REPO, UPDATE_BRANCH)
        
        print(f"\nChecking for update on branch: {UPDATE_BRANCH}...")
        
        if ota.check_for_updates():
            print("New update found! Downloading and installing...")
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
        
else:
    # 接続失敗時、OTAは実行せず local の main.py を実行
    print("\nOTA skipped due to no network connection.")

# 3. boot.pyの実行が完了すると、main.pyが実行されます
print("--- Boot Sequence Complete ---")
