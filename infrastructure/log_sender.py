import logging

from domain.ports import NotificationSender

log = logging.getLogger("notifications")


class LogNotificationSender(NotificationSender):
    # i MVP'en simuleres udsendelsen ved at skrive til loggen
    # der står kun linje og årsag, ingen persondata
    def send(self, notification):
        log.info("varsel %s: %s (linje %s)", notification.notification_id,
                 notification.cause.text, notification.line.line_id)
