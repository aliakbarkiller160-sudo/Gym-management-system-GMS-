from models.plan import MembershipPlan
from models.member import Member
from models.trainer import Trainer

def main():
    print("=== Gym Management System (Initial Setup) ===")
    
    monthly_plan = MembershipPlan("Monthly Standard", 1, 3000)
    member1 = Member("M-101", "Ali Akbar", "0300-1234567", monthly_plan)
    trainer1 = Trainer("T-01", "Usman Khan", "0321-7654321", "Strength & Conditioning")

    print(member1.get_details())
    print(trainer1.get_details())

if __name__ == "__main__":
    main()
