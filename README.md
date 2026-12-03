# 🏋️ Gym Management System (Python OOP)

## 📌 Problem Statement
Many gyms manage member registrations, fee payments, attendance, and membership records manually. This creates problems such as lost records, payment confusion, duplicate entries, and difficulty tracking memberships. Our project aims to solve these issues by developing a Gym Management System that automates registration, membership management, fee tracking, and attendance in one place, making gym operations easier, faster, and more organized.

## 📖 Project Description
The **Gym Management System** is a software application designed to manage gym operations efficiently. It allows users to register as members, choose membership plans, manage payments, track attendance, and view membership details. Admins can manage members, trainers, and membership packages. The system is developed using **Object-Oriented Programming (OOP)** concepts to ensure organized, reusable, and maintainable code.

## 🚀 Core Features
- **Member Management:** Register new members, update profiles, search records, and track active/expired memberships.
- **Membership Plans:** Create and assign packages (Monthly, Quarterly, Yearly) with expiry tracking.
- **Fee & Payment Tracking:** Record payments, track paid/pending dues, and view payment history.
- **Attendance System:** Daily check-in/check-out tracking with validation for active memberships.
- **Trainer & Admin Control:** Manage trainers, assign trainers to members, and handle system operations.

## 🧠 OOP Concepts Used
- **Encapsulation:** Protecting sensitive member and payment data.
- **Inheritance:** `Member`, `Trainer`, and `Admin` classes inheriting from a base `Person` class.
- **Polymorphism:** Method overriding (e.g., `get_details()`) across user roles.
- **Abstraction:** Clean separation of business logic and data storage.

## 🌿 Repository Branching Structure
- `main` — Production-ready stable code
- `development` — Integration branch for team development
- `<member-name>` — Individual branches for each team member
