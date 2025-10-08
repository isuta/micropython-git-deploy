# ota_updater.py
# GitHubのRaw URLからファイルをダウンロードし、Pico W上のファイルを更新する

import urequests
import os
import machine
import time

class OTAUpdater:
    def __init__(self, user, repo, branch, files_to_update=['main.py']):
        """
        OTA Updaterの初期化
        :param user: GitHubユーザー名
        :param repo: GitHubリポジトリ名
        :param branch: 更新をチェックするブランチ名 (例: 'main' や 'develop')
        :param files_to_update: 更新対象のファイル名リスト
        """
        self.user = user
        self.repo = repo
        self.branch = branch
        self.files_to_update = files_to_update
        
        # GitHub Raw ContentのベースURL
        self.base_url = f"https://raw.githubusercontent.com/{user}/{repo}/{branch}/"

        # バージョン管理ファイル名
        self.version_file_name = '.current_version'

        print(f"OTA Initialized for branch: {self.branch}")


    def _get_remote_version(self):
        """GitHubからリモートのバージョン（最新コミットハッシュ）を取得する"""
        version_url = self.base_url + self.version_file_name
        try:
            # .current_versionファイルの内容（コミットハッシュなど）を取得
            response = urequests.get(version_url)
            if response.status_code == 200:
                remote_version = response.text.strip()
                response.close()
                return remote_version
            else:
                print(f"Error accessing remote version file: HTTP {response.status_code}")
                response.close()
                return None
        except Exception as e:
            print(f"Network error while getting remote version: {e}")
            return None


    def _get_local_version(self):
        """ローカルに保存されているバージョン情報を取得する"""
        try:
            with open(self.version_file_name, 'r') as f:
                return f.read().strip()
        except OSError:
            # ファイルがない場合は古いバージョンと見なす
            return '0'


    def check_for_updates(self):
        """更新が必要かどうかを確認する"""
        remote_version = self._get_remote_version()
        local_version = self._get_local_version()
        
        if remote_version is None:
            return False # ネットワークエラーなどでリモートバージョン取得失敗

        if remote_version != local_version:
            print(f"Local version: {local_version}, Remote version: {remote_version}")
            return True
        else:
            return False


    def download_and_install_update(self):
        """ファイルをダウンロードして更新し、再起動する"""
        
        remote_version = self._get_remote_version()
        if remote_version is None:
            print("Update failed: Could not get remote version.")
            return

        for filename in self.files_to_update:
            file_url = self.base_url + filename
            print(f"  Downloading {filename}...")
            
            try:
                # 1. ファイルをダウンロード
                response = urequests.get(file_url)
                if response.status_code != 200:
                    print(f"  [ERROR] Failed to download {filename}: HTTP {response.status_code}")
                    response.close()
                    continue
                
                # 2. 一時ファイルに書き込み (安全性の向上)
                temp_filename = filename + '.tmp'
                with open(temp_filename, 'w') as f:
                    f.write(response.text)
                response.close()
                
                # 3. 既存ファイルを削除して一時ファイルをリネーム
                if filename in os.listdir():
                    os.remove(filename)
                os.rename(temp_filename, filename)
                print(f"  {filename} updated successfully.")
                
            except Exception as e:
                print(f"  [CRITICAL ERROR] Failed to update {filename}: {e}")
                # 失敗した場合、次のファイルに進むか、処理を中断するかは設計による
                return # 致命的なエラーとして中断

        # 4. バージョンファイルを更新
        try:
            with open(self.version_file_name, 'w') as f:
                f.write(remote_version)
            print(f"Version updated to {remote_version}.")
        except Exception as e:
            print(f"Failed to update version file: {e}")

        # 5. 更新を適用するために再起動
        print("Update complete. Soft rebooting in 3 seconds...")
        time.sleep(3)
        machine.reset()


# --- 使用例 ---
# secrets.pyから設定がロードされます。
# ota = OTAUpdater(GITHUB_USER, GITHUB_REPO, UPDATE_BRANCH)
# if ota.check_for_updates():
#     ota.download_and_install_update()
