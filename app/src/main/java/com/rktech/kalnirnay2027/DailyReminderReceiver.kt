package com.rktech.kalnirnay2027

import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.core.app.NotificationCompat
import java.util.Calendar

class DailyReminderReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val title = intent.getStringExtra("title") ?: "कालनिर्णय 2027"
        val msg = intent.getStringExtra("msg") ?: "आजचे पंचांग, तिथी आणि शुभ वेळ पहा!"
        val id = intent.getIntExtra("id", 1)

        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val chId = "kalnirnay_daily"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            nm.createNotificationChannel(
                NotificationChannel(chId, "Daily Panchang Reminders", NotificationManager.IMPORTANCE_DEFAULT)
            )
        }

        val openIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val pi = PendingIntent.getActivity(
            context, id, openIntent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val notif = NotificationCompat.Builder(context, chId)
            .setSmallIcon(R.drawable.ic_app)
            .setContentTitle(title)
            .setContentText(msg)
            .setAutoCancel(true)
            .setContentIntent(pi)
            .build()

        nm.notify(id, notif)
    }

    companion object {
        fun scheduleAll(context: Context) {
            val alarms = listOf(
                Triple(7, 30, Pair("🌅 सुप्रभात! आजचे पंचांग पहा", "आजची तिथी, नक्षत्र आणि शुभ मुहूर्त जाणून घ्या.")),
                Triple(13, 0, Pair("♈ आजचे राशिभविष्य व राहुकाळ", "तुमच्या राशीसाठी आजचा दिवस कसा राहील? लगेच तपासा.")),
                Triple(19, 30, Pair("🌙 उद्याचे सण व तिथी विशेष", "उद्याचे व्रतवैकल्ये, अमावस्या/पौर्णिमा आणि शुभ वेळ पहा."))
            )
            val am = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
            alarms.forEachIndexed { idx, item ->
                val intent = Intent(context, DailyReminderReceiver::class.java).apply {
                    putExtra("id", idx + 1)
                    putExtra("title", item.third.first)
                    putExtra("msg", item.third.second)
                }
                val pi = PendingIntent.getBroadcast(
                    context, idx + 100, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                val cal = Calendar.getInstance().apply {
                    set(Calendar.HOUR_OF_DAY, item.first)
                    set(Calendar.MINUTE, item.second)
                    set(Calendar.SECOND, 0)
                    if (before(Calendar.getInstance())) add(Calendar.DAY_OF_YEAR, 1)
                }
                am.setInexactRepeating(AlarmManager.RTC_WAKEUP, cal.timeInMillis, AlarmManager.INTERVAL_DAY, pi)
            }
        }
    }
}
