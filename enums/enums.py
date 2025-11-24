import enum
class PaymentStatus(enum.Enum):
    pending = "pending"
    success = "success"
    failed = "failed"
