from datetime import datetime, date
import os
import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session
from database import SessionLocal
from models import ScheduleTask, NotificationLog
from services.fonnte import send_whatsapp_message

jakarta_tz = pytz.timezone("Asia/Jakarta")

PAYDAY_DAY = int(os.getenv("PAYDAY_DAY", "1"))
PAYDAY_HOUR = int(os.getenv("PAYDAY_HOUR", "8"))

def get_today_summary(db: Session, today: date):
    tasks = db.query(ScheduleTask).filter(ScheduleTask.scheduled_date == today).all()
    events = [t for t in tasks if t.item_type == 'event']
    todo_list = [t for t in tasks if t.item_type == 'task']
    
    msg = f"🌅 *DAILY BRIEFING* - {today.strftime('%d %B %Y')}\n\n"
    
    if events:
        msg += "📅 *Jadwal Acara Hari Ini:*\n"
        for ev in events:
            time_str = ev.scheduled_time.strftime('%H:%M') if ev.scheduled_time else 'Sepanjang hari'
            msg += f"- [{time_str}] {ev.title}\n"
    else:
        msg += "📅 *Jadwal Acara:* Tidak ada agenda khusus hari ini.\n"
        
    msg += "\n"
    
    if todo_list:
        msg += "📝 *Daftar Tugas (To-Do):*\n"
        for td in todo_list:
            status_icon = "✅" if td.status == 'done' else "⏳"
            msg += f"- {status_icon} {td.title} ({td.status})\n"
    else:
        msg += "📝 *Daftar Tugas:* Tidak ada tugas tercatat.\n"
        
    return msg

def get_evening_evaluation_summary(db: Session, today: date):
    # Uncompleted tasks from today or previous days
    pending_tasks = db.query(ScheduleTask).filter(
        ScheduleTask.scheduled_date <= today,
        ScheduleTask.status.in_(['pending', 'rescheduled'])
    ).all()
    
    msg = f"🌙 *EVALUASI & INPUT SORE* - {today.strftime('%d %B %Y')}\n\n"
    msg += "1️⃣ Jangan lupa input kegiatan/tugas baru hari ini jika ada yang terlewat dicatat ke Web App.\n\n"
    
    if pending_tasks:
        msg += "⚠️ *Daftar Kegiatan Belum Selesai / Terlewat:*\n"
        for pt in pending_tasks:
            msg += f"- [{pt.scheduled_date}] {pt.title} (Status: {pt.status})\n"
        msg += "\nSilakan buka Web App untuk menandai Selesai, Reschedule, atau Batalkan.\n"
    else:
        msg += "🎉 Luar biasa! Semua tugas dan agenda hingga hari ini sudah beres.\n"
        
    return msg

def job_morning_briefing():
    db = SessionLocal()
    try:
        today = datetime.now(jakarta_tz).date()
        # Check if already sent today
        logged = db.query(NotificationLog).filter(
            NotificationLog.notification_date == today,
            NotificationLog.message_type == 'morning_briefing'
        ).first()
        
        if logged and logged.status == 'sent':
            return
            
        message = get_today_summary(db, today)
        res = send_whatsapp_message(message)
        
        status = 'sent' if res.get('status') else 'failed'
        if not logged:
            new_log = NotificationLog(
                notification_date=today,
                message_type='morning_briefing',
                status=status
            )
            db.add(new_log)
        else:
            logged.status = status
        db.commit()
    except Exception as e:
        print(f"Error in job_morning_briefing: {e}")
    finally:
        db.close()

def job_evening_evaluation():
    db = SessionLocal()
    try:
        today = datetime.now(jakarta_tz).date()
        logged = db.query(NotificationLog).filter(
            NotificationLog.notification_date == today,
            NotificationLog.message_type == 'evening_evaluation'
        ).first()
        
        if logged and logged.status == 'sent':
            return
            
        message = get_evening_evaluation_summary(db, today)
        res = send_whatsapp_message(message)
        
        status = 'sent' if res.get('status') else 'failed'
        if not logged:
            new_log = NotificationLog(
                notification_date=today,
                message_type='evening_evaluation',
                status=status
            )
            db.add(new_log)
        else:
            logged.status = status
        db.commit()
    except Exception as e:
        print(f"Error in job_evening_evaluation: {e}")
    finally:
        db.close()

def job_payday_reminder():
    db = SessionLocal()
    try:
        today = datetime.now(jakarta_tz).date()
        logged = db.query(NotificationLog).filter(
            NotificationLog.notification_date == today,
            NotificationLog.message_type == 'payday'
        ).first()

        if logged and logged.status == 'sent':
            return

        msg = (
            f"💰 *PENGINGAT TANGGAL MUDA* - {today.strftime('%d %B %Y')}\n\n"
            "Waktunya mencatat pemasukan bulan ini di Web App:\n"
            "1. Input pemasukan bulanan.\n"
            "2. Alokasikan pos tabungan / dana darurat.\n"
            "3. Cek pengeluaran rutin & cicilan bulan ini.\n\n"
            "Sistem akan menghitung sisa uang serta jatah harian/mingguan otomatis."
        )
        res = send_whatsapp_message(msg)

        status = 'sent' if res.get('status') else 'failed'
        if not logged:
            db.add(NotificationLog(
                notification_date=today,
                message_type='payday',
                status=status
            ))
        else:
            logged.status = status
        db.commit()
    except Exception as e:
        print(f"Error in job_payday_reminder: {e}")
    finally:
        db.close()

def check_startup_catchup():
    """
    Startup catch-up logic when backend starts mid-day.
    """
    db = SessionLocal()
    try:
        now_dt = datetime.now(jakarta_tz)
        today = now_dt.date()
        hour = now_dt.hour
        
        print(f"Running startup catch-up check at {now_dt.strftime('%Y-%m-%d %H:%M:%S')}...")
        
        # Morning range: 06:00 to 11:59
        if 6 <= hour < 12:
            logged = db.query(NotificationLog).filter(
                NotificationLog.notification_date == today,
                NotificationLog.message_type == 'morning_briefing'
            ).first()
            if not logged or logged.status != 'sent':
                print("Catch-up: Sending missed Morning Briefing...")
                job_morning_briefing()
                
        # Evening range: 15:00 to 22:00
        elif 15 <= hour <= 22:
            logged = db.query(NotificationLog).filter(
                NotificationLog.notification_date == today,
                NotificationLog.message_type == 'evening_evaluation'
            ).first()
            if not logged or logged.status != 'sent':
                print("Catch-up: Sending missed Evening Evaluation...")
                job_evening_evaluation()

        # Payday reminder: only if today is the configured payday and still in active session
        if today.day == PAYDAY_DAY and 6 <= hour <= 22:
            logged = db.query(NotificationLog).filter(
                NotificationLog.notification_date == today,
                NotificationLog.message_type == 'payday'
            ).first()
            if not logged or logged.status != 'sent':
                print("Catch-up: Sending missed Payday reminder...")
                job_payday_reminder()
                
    except Exception as e:
        print(f"Error in startup catch-up: {e}")
    finally:
        db.close()

# Initialize APScheduler
scheduler = BackgroundScheduler(timezone=jakarta_tz)

def init_scheduler():
    # Schedule daily briefing at 07:00
    scheduler.add_job(job_morning_briefing, 'cron', hour=7, minute=0, id='morning_briefing_job')
    # Schedule evening evaluation at 17:00
    scheduler.add_job(job_evening_evaluation, 'cron', hour=17, minute=0, id='evening_evaluation_job')
    # Payday reminder on configured day of month
    scheduler.add_job(job_payday_reminder, 'cron', day=PAYDAY_DAY, hour=PAYDAY_HOUR, minute=0, id='payday_job')
    
    scheduler.start()
    print("APScheduler started successfully.")
    
    # Run startup catch-up check
    check_startup_catchup()
