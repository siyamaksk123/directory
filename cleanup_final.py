#!/usr/bin/env python3
"""
پاک‌سازی امن و سریع دایرکتوری data
استفاده از rsync - مطمئن‌ترین و سریع‌ترین روش
"""

import os
import sys
import time
import signal
import subprocess
from pathlib import Path

class FastSafeCleanup:
    def __init__(self, target_path="./data"):
        self.target_path = Path(target_path).absolute()
        self.current_dir = Path.cwd().absolute()
        self.start_time = None
        
        # تنظیم signal handler
        signal.signal(signal.SIGINT, self._handle_interrupt)
    
    def _handle_interrupt(self, signum, frame):
        """مدیریت Ctrl+C"""
        print("\n\n⚠️  دریافت Ctrl+C - در حال خاتمه ایمن...")
        
        # نمایش وضعیت فعلی
        if self.start_time:
            elapsed = time.time() - self.start_time
            print(f"⏱️  زمان سپری شده: {elapsed:.1f} ثانیه")
        
        print("✅ پاک‌سازی ایمن متوقف شد.")
        sys.exit(0)
    
    def _check_safety(self):
        """بررسی ایمنی پاک‌سازی"""
        print("🔍 بررسی ایمنی...")
        
        # ۱. بررسی وجود مسیر
        if not self.target_path.exists():
            print(f"❌ مسیر وجود ندارد: {self.target_path}")
            return False
        
        # ۲. جلوگیری از پاک‌سازی دایرکتوری جاری یا والد
        if self.target_path == self.current_dir:
            print("❌ نمی‌توان دایرکتوری جاری را پاک کرد!")
            return False
        
        if self.current_dir.is_relative_to(self.target_path):
            print("❌ نمی‌توان دایرکتوری والد را پاک کرد!")
            return False
        
        # ۳. بررسی مسیرهای حیاتی
        critical_paths = [
            Path("/"),
            Path.home(),
            Path("/etc"),
            Path("/usr"),
            Path("/bin"),
            Path("/var"),
        ]
        
        for critical in critical_paths:
            if self.target_path == critical:
                print(f"❌ نمی‌توان مسیر حیاتی را پاک کرد: {critical}")
                return False
        
        print("✅ بررسی ایمنی تکمیل شد")
        return True
    
    def _count_items(self):
        """شمارش آیتم‌های موجود"""
        print("📊 شمارش آیتم‌ها...")
        
        try:
            # شمارش با find (سریع‌ترین روش)
            cmd = ['find', str(self.target_path), '-type', 'd']
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                dirs = [d for d in result.stdout.strip().split('\n') if d]
                dir_count = len(dirs)
                
                # تخمین فایل‌ها (هر دایرکتوری یک فایل marker دارد)
                file_count = dir_count
                total_items = dir_count + file_count
                
                print(f"📁 دایرکتوری‌ها: {dir_count:,}")
                print(f"📄 فایل‌ها (تخمینی): {file_count:,}")
                print(f"📦 کل آیتم‌ها: {total_items:,}")
                
                return dir_count, file_count
            else:
                print("⚠️  خطا در شمارش")
                return 0, 0
                
        except Exception as e:
            print(f"❌ خطا در شمارش: {e}")
            return 0, 0
    
    def _show_disk_usage(self):
        """نمایش فضای دیسک"""
        try:
            result = subprocess.run(
                ['du', '-sh', str(self.target_path)],
                capture_output=True,
                text=True
            )
            if result.stdout:
                size = result.stdout.strip()
                print(f"💾 فضای مصرفی: {size}")
                return size
        except:
            pass
        return "نامعلوم"
    
    def _cleanup_with_rsync(self):
        """
        پاک‌سازی با rsync - مطمئن‌ترین و سریع‌ترین روش
        """
        print("\n🚀 شروع پاک‌سازی با rsync...")
        
        try:
            # ایجاد یک دایرکتوری خالی موقت
            import tempfile
            with tempfile.TemporaryDirectory() as empty_dir:
                print(f"📂 ایجاد دایرکتوری خالی موقت: {empty_dir}")
                
                # استفاده از rsync برای همگام‌سازی با خالی
                # rsync -a --delete: حذف recursive و حفظ permissions
                cmd = [
                    'rsync', '-a', '--delete', '--stats',
                    empty_dir + '/',
                    str(self.target_path) + '/'
                ]
                
                print("🔄 در حال حذف فایل‌ها و دایرکتوری‌ها...")
                
                # اجرای rsync
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                # نمایش progress
                while True:
                    output = process.stderr.readline()
                    if output == '' and process.poll() is not None:
                        break
                    if output:
                        # نمایش خطوط پیشرفت
                        if 'deleting' in output.lower():
                            sys.stdout.write('.')
                            sys.stdout.flush()
                
                # گرفتن خروجی
                stdout, stderr = process.communicate()
                
                if process.returncode == 0:
                    print("\n✅ rsync با موفقیت اجرا شد")
                    
                    # نمایش آمار
                    if stdout:
                        lines = stdout.split('\n')
                        for line in lines:
                            if 'Number of files' in line or 'Total file size' in line:
                                print(f"  📊 {line.strip()}")
                    
                    # حذف نهایی دایرکتوری اگر خالی است
                    try:
                        self.target_path.rmdir()
                        print(f"✅ دایرکتوری اصلی حذف شد")
                    except:
                        print(f"⚠️  دایرکتوری اصلی حذف نشد (ممکن است خالی نباشد)")
                    
                    return True
                else:
                    print(f"\n❌ خطا در rsync: {stderr}")
                    return False
                    
        except Exception as e:
            print(f"❌ خطا در پاک‌سازی با rsync: {e}")
            return False
    
    def _cleanup_with_find(self):
        """
        روش جایگزین: پاک‌سازی با find (برای مواقعی که rsync نیست)
        """
        print("\n🔧 استفاده از روش find...")
        
        try:
            # مرحله ۱: حذف همه فایل‌ها
            print("  حذف فایل‌ها...")
            cmd_files = ['find', str(self.target_path), '-type', 'f', '-delete']
            result1 = subprocess.run(cmd_files, capture_output=True, text=True)
            
            if result1.returncode != 0:
                print(f"  ⚠️  خطا در حذف فایل‌ها: {result1.stderr[:100]}")
            
            # مرحله ۲: حذف دایرکتوری‌های خالی (چندین بار)
            print("  حذف دایرکتوری‌های خالی...")
            for i in range(1, 11):
                cmd_dirs = ['find', str(self.target_path), '-type', 'd', '-empty', '-delete']
                result2 = subprocess.run(cmd_dirs, capture_output=True, text=True)
                
                if result2.returncode == 0:
                    deleted = len(result2.stdout.strip().split('\n'))
                    if deleted > 0:
                        print(f"  دور {i}: {deleted} دایرکتوری حذف شد")
                    else:
                        print(f"  ✅ همه دایرکتوری‌ها حذف شدند")
                        break
                else:
                    print(f"  ⚠️  خطا در دور {i}: {result2.stderr[:100]}")
            
            # مرحله ۳: تلاش برای حذف دایرکتوری اصلی
            try:
                self.target_path.rmdir()
                print("  ✅ دایرکتوری اصلی حذف شد")
            except:
                print("  ⚠️  دایرکتوری اصلی حذف نشد")
            
            return True
            
        except Exception as e:
            print(f"❌ خطا در پاک‌سازی با find: {e}")
            return False
    
    def run(self, force=False):
        """اجرای اصلی پاک‌سازی"""
        print("=" * 70)
        print("🛡️  پاک‌سازی امن و سریع دایرکتوری data")
        print("=" * 70)
        
        # بررسی ایمنی
        if not self._check_safety():
            return False
        
        # شمارش آیتم‌ها
        dir_count, file_count = self._count_items()
        
        if dir_count == 0:
            print("✅ دایرکتوری خالی است یا وجود ندارد.")
            return True
        
        total_items = dir_count + file_count
        
        # نمایش فضای دیسک
        disk_usage = self._show_disk_usage()
        
        # تأیید کاربر
        if not force:
            print(f"\n⚠️  ⚠️  ⚠️  هشدار!")
            print(f"شما در حال پاک کردن {total_items:,} آیتم هستید.")
            print(f"مسیر: {self.target_path}")
            print(f"فضای مصرفی: {disk_usage}")
            
            confirm = input("\nبرای ادامه عبارت 'DELETE ALL' را تایپ کنید: ").strip()
            if confirm != "DELETE ALL":
                print("❌ پاک‌سازی لغو شد.")
                return False
        
        print(f"\n🚀 شروع پاک‌سازی...")
        print(f"مسیر: {self.target_path}")
        print(f"آیتم‌ها: {total_items:,}")
        print("-" * 70)
        
        self.start_time = time.time()
        
        # انتخاب روش پاک‌سازی
        try:
            # بررسی وجود rsync
            subprocess.run(['which', 'rsync'], capture_output=True, check=True)
            use_rsync = True
            print("✅ استفاده از rsync (سریع‌ترین و مطمئن‌ترین)")
        except:
            use_rsync = False
            print("⚠️  rsync یافت نشد، استفاده از find")
        
        # اجرای پاک‌سازی
        if use_rsync:
            success = self._cleanup_with_rsync()
        else:
            success = self._cleanup_with_find()
        
        # نمایش نتایج
        elapsed = time.time() - self.start_time
        
        print("\n" + "=" * 70)
        if success:
            print("✅ پاک‌سازی با موفقیت تکمیل شد!")
            print(f"⏱️  زمان: {elapsed:.1f} ثانیه")
            
            if elapsed > 0:
                rate = total_items / elapsed
                print(f"⚡ سرعت: {rate:.0f} آیتم/ثانیه")
            
            # بررسی نهایی
            if not self.target_path.exists():
                print("📁 دایرکتوری کاملاً حذف شد.")
            else:
                print("⚠️  دایرکتوری هنوز وجود دارد (ممکن است خالی نباشد).")
        else:
            print("❌ پاک‌سازی ناموفق بود.")
            print("ممکن است نیاز به بررسی دستی داشته باشید.")
        
        print("=" * 70)
        return success

def main():
    """تابع اصلی"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='پاک‌سازی امن و سریع دایرکتوری data',
        epilog="""
مثال‌ها:
  %(prog)s                    # پاک‌سازی با تأیید
  %(prog)s --force            # پاک‌سازی بدون تأیید
  %(prog)s --path ./my_data   # پاک‌سازی مسیر خاص
        """
    )
    
    parser.add_argument('--path', type=str, default="./data",
                       help='مسیر دایرکتوری برای پاک‌سازی')
    parser.add_argument('--force', action='store_true',
                       help='پاک‌سازی بدون درخواست تأیید')
    
    args = parser.parse_args()
    
    cleaner = FastSafeCleanup(args.path)
    cleaner.run(force=args.force)

if __name__ == "__main__":
    # بررسی پایتون 3
    if sys.version_info < (3, 6):
        print("نیاز به پایتون 3.6 یا بالاتر")
        sys.exit(1)
    
    main()