"""
抖音直播弹幕获取脚本
读取 url.txt 中的直播间地址，实时获取弹幕并以"用户：弹幕"覆盖写入 dm.txt。
断线自动重连（5 秒间隔）。Ctrl+C 退出。
"""
from __future__ import annotations
from typing import Optional
import re
import sys
import time

from douyin_live_chat import DouyinLiveWebFetcher


def extract_room_id(url: str) -> Optional[str]:
    """从抖音直播间 URL 提取 room_id（纯数字）"""
    url = url.strip()
    if not url:
        return None
    # 匹配 live.douyin.com/<数字>
    m = re.search(r'live\.douyin\.com/(\d+)', url)
    if m:
        return m.group(1)
    # 如果本身就是纯数字
    if url.isdigit():
        return url
    return None


def read_room_id(path: str = "url.txt") -> str:
    """从 url.txt 第一行提取 room_id"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            line = f.readline()
    except FileNotFoundError:
        print(f"错误：文件 {path} 不存在")
        sys.exit(1)

    if not line.strip():
        print(f"错误：{path} 为空")
        sys.exit(1)

    room_id = extract_room_id(line)
    if not room_id:
        print(f"错误：无法从 '{line.strip()}' 提取直播间 ID，支持格式: https://live.douyin.com/<id> 或纯数字")
        sys.exit(1)
    return room_id


def create_callback(output_path: str = "dm.txt"):
    """返回一个回调函数，接收弹幕数据并覆盖写入文件"""
    def on_chat(data: dict):
        nick = data.get("nick_name", "未知用户")
        content = data.get("content", "")
        line = f"{nick}：{content}"
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(line)
        except Exception as e:
            print(f"写入文件失败: {e}")
        else:
            print(line)
    return on_chat


def main():
    room_id = read_room_id()
    print(f"直播间 ID: {room_id}")

    retry_count = 0
    max_retries = 10
    backoff = 1  # seconds

    while True:
        fetcher = DouyinLiveWebFetcher(room_id, chat_callback=create_callback())
        start_time = time.time()
        try:
            print("正在连接直播间...")
            fetcher.start()
        except KeyboardInterrupt:
            print("\n正在退出...")
            fetcher.stop()
            break
        except OSError as e:
            print(f"连接错误: {e}")
            fetcher.stop()
        except Exception as e:
            # Unexpected error — don't silently swallow
            print(f"未预期的错误: {e}")
            fetcher.stop()
            break

        elapsed = time.time() - start_time
        if elapsed > 5:
            # Connected successfully and ran for a while, reset backoff
            retry_count = 0
            backoff = 1
            print("连接断开，5 秒后重连...")
            try:
                time.sleep(5)
            except KeyboardInterrupt:
                print("\n正在退出...")
                break
        else:
            retry_count += 1
            if retry_count > max_retries:
                print(f"重连失败，已达最大重试次数 ({max_retries})")
                break
            print(f"连接失败，{backoff} 秒后重试 ({retry_count}/{max_retries})...")
            try:
                time.sleep(backoff)
            except KeyboardInterrupt:
                print("\n正在退出...")
                break
            backoff = min(backoff * 2, 60)

    print("已退出。")


if __name__ == "__main__":
    main()
