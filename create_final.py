#!/usr/bin/env python3
"""
ایجاد 100 میلیون دایرکتوری با ساختار فشرده و سریع
نام دایرکتوری‌ها: 1 تا 100000000
ساختار: ./data/xxx/xxx/xxx/id
"""

import os
import sys
import time
import math
from pathlib import Path
import multiprocessing as mp

def create_hierarchical_dir(dir_id, base_path):
    """
    ایجاد یک دایرکتوری با ساختار هیرارشی فشرده
    ساختار: base/xxx/xxx/xxx/id
    مثال: 12345678 -> data/012/345/678/12345678
    """
    # تبدیل به رشته 9 رقمی با صفر در ابتدا
    dir_str = f"{dir_id:09d}"
    
    # تقسیم به 3 بخش 3 رقمی
    part1 = dir_str[0:3]
    part2 = dir_str[3:6]
    part3 = dir_str[6:9]
    
    # ساخت مسیر کامل
    dir_path = base_path / part1 / part2 / part3 / str(dir_id)
    
    try:
        dir_path.mkdir(parents=True, exist_ok=True)
        return True
    except Exception:
        return False

def worker_batch(args):
    """تابع worker برای ایجاد دسته‌ای از دایرکتوری‌ها"""
    start, end, base_path, worker_id = args
    created = 0
    
    print(f"Worker {worker_id}: شروع {start:,} تا {end:,}")
    batch_start = time.time()
    
    for dir_id in range(start, end + 1):
        if create_hierarchical_dir(dir_id, base_path):
            created += 1
        
        # نمایش پیشرفت
        if created % 50000 == 0:
            elapsed = time.time() - batch_start
            rate = created / elapsed
            print(f"Worker {worker_id}: {created:,} ایجاد ({rate:.0f}/ثانیه)")
    
    batch_time = time.time() - batch_start
    return {'worker': worker_id, 'created': created, 'time': batch_time}

def main():
    print("=" * 70)
    print("ایجاد 100 میلیون دایرکتوری - نسخه نهایی")
    print("=" * 70)
    
    # تنظیمات
    BASE_DIR = Path("./data")  # در کنار فایل‌ها
    TOTAL_DIRS = 400000
    
    # ایجاد دایرکتوری اصلی
    BASE_DIR.mkdir(exist_ok=True)
    print(f"📁 مسیر ذخیره: {BASE_DIR.absolute()}")
    
    # محاسبه تعداد workerها
    num_workers = min(mp.cpu_count() * 2, 32)
    batch_size = TOTAL_DIRS // num_workers
    
    print(f"🔢 تعداد دایرکتوری‌ها: {TOTAL_DIRS:,}")
    print(f"⚙️  تعداد workerها: {num_workers}")
    print(f"📦 اندازه هر batch: {batch_size:,}")
    
    # تخمین فضای مورد نیاز (هر دایرکتوری ~4KB)
    estimated_gb = TOTAL_DIRS * 4096 / (1024**3)
    print(f"💾 فضای تخمینی: {estimated_gb:.1f} GB")
    
    # تأیید کاربر
    confirm = input("\nآیا ادامه دهیم؟ (yes/no): ").strip().lower()
    if confirm != "yes":
        print("❌ لغو شد.")
        return
    
    # آماده‌سازی آرگومان‌ها برای workerها
    tasks = []
    start_num = 1
    
    for i in range(num_workers):
        end_num = start_num + batch_size - 1
        if i == num_workers - 1:  # آخرین worker باقیمانده را می‌گیرد
            end_num = TOTAL_DIRS
        tasks.append((start_num, end_num, BASE_DIR, i + 1))
        start_num = end_num + 1
    
    # اجرای موازی
    print("\n🚀 شروع ایجاد دایرکتوری‌ها...")
    print("-" * 70)
    
    global_start = time.time()
    
    try:
        with mp.Pool(processes=num_workers) as pool:
            results = pool.map(worker_batch, tasks)
        
        # جمع‌بندی نتایج
        total_created = sum(r['created'] for r in results)
        total_time = time.time() - global_start
        
        print("\n" + "=" * 70)
        print("✅ تکمیل شد!")
        print("=" * 70)
        
        for result in results:
            rate = result['created'] / result['time']
            print(f"Worker {result['worker']}: {result['created']:,} دایرکتوری, "
                  f"{result['time']:.1f} ثانیه, {rate:.0f}/ثانیه")
        
        print("-" * 70)
        print(f"📊 کل ایجاد شده: {total_created:,}")
        print(f"⏱️  زمان کل: {total_time:.1f} ثانیه ({total_time/60:.1f} دقیقه)")
        print(f"⚡ سرعت متوسط: {total_created/total_time:.0f} دایرکتوری/ثانیه")
        
        # بررسی فضای دیسک
        import subprocess
        try:
            result = subprocess.run(
                ['du', '-sh', str(BASE_DIR)],
                capture_output=True, text=True
            )
            print(f"💾 فضای مصرفی: {result.stdout.strip()}")
        except:
            pass
        
        # نمایش نمونه
        print("\n📂 نمونه ساختار:")
        sample_path = BASE_DIR / "000" / "000" / "000" / "1"
        if sample_path.exists():
            print(f"  {sample_path.relative_to(BASE_DIR)}")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  متوقف شد توسط کاربر.")
    
    except Exception as e:
        print(f"\n❌ خطا: {e}")

if __name__ == "__main__":
    # بررسی پایتون 3
    if sys.version_info < (3, 6):
        print("نیاز به پایتون 3.6 یا بالاتر")
        sys.exit(1)
    
    main()