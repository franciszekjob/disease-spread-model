from __future__ import annotations

import csv
import random
from dataclasses import dataclass, field
from pathlib import Path

from .config import CampusConfig, PopulationConfig, ScheduleTemplate


@dataclass(slots=True)
class ClassSession:
    weekday: int
    start_hour: int
    duration_hours: int


@dataclass(slots=True)
class ClassGroup:
    group_id: str
    sessions: list[ClassSession]
    member_ids: list[int] = field(default_factory=list)


@dataclass(slots=True)
class Household:
    household_id: str
    residence_type: str
    member_ids: list[int] = field(default_factory=list)


@dataclass(slots=True)
class SocialEventTemplate:
    event_id: str
    weekday: int
    start_hour: int
    duration_hours: int
    capacity: int


@dataclass(slots=True)
class StudentProfile:
    agent_id: int
    year: int
    major: str
    class_group_ids: list[str]
    household_id: str
    residence_type: str
    sociability: float
    compliance: float


@dataclass(slots=True)
class CampusDataset:
    students: list[StudentProfile]
    class_groups: dict[str, ClassGroup]
    households: dict[str, Household]
    events: list[SocialEventTemplate]
    student_class_slots: dict[int, dict[int, str]]


def generate_campus(
    population: PopulationConfig,
    campus: CampusConfig,
    schedule: ScheduleTemplate,
    rng: random.Random,
) -> CampusDataset:
    if campus.students_csv:
        return _load_from_files(population, campus, schedule, rng)
    return _generate_synthetic(population, campus, schedule, rng)


def _generate_synthetic(
    population: PopulationConfig,
    campus: CampusConfig,
    schedule: ScheduleTemplate,
    rng: random.Random,
) -> CampusDataset:
    majors = [
        "Informatyka",
        "Automatyka",
        "Mechanika",
        "Energetyka",
        "Matematyka Stosowana",
        "Zarzadzanie",
    ]
    households = _create_households(population, campus, rng)
    students: list[StudentProfile] = []

    for agent_id, household in enumerate(households.values()):
        for member_id in household.member_ids:
            sociability = min(1.0, max(0.0, rng.gauss(population.mean_sociability, 0.18)))
            compliance = min(
                1.0,
                max(0.0, rng.gauss(population.mean_compliance, population.compliance_stddev)),
            )
            students.append(
                StudentProfile(
                    agent_id=member_id,
                    year=(member_id % 5) + 1,
                    major=majors[member_id % len(majors)],
                    class_group_ids=[],
                    household_id=household.household_id,
                    residence_type=household.residence_type,
                    sociability=sociability,
                    compliance=compliance,
                )
            )

    students.sort(key=lambda student: student.agent_id)

    class_groups = _create_class_groups(campus, schedule, rng)
    student_slot_usage: dict[int, set[int]] = {student.agent_id: set() for student in students}
    target_memberships = max(
        1,
        round(campus.class_group_count * campus.class_group_size / max(1, population.size)),
    )

    shuffled_ids = [student.agent_id for student in students]
    rng.shuffle(shuffled_ids)

    for index, group in enumerate(class_groups.values()):
        preferred_student_id = shuffled_ids[index % len(shuffled_ids)]
        _assign_student_to_group(preferred_student_id, group, students, student_slot_usage)

    group_ids = list(class_groups.keys())
    for group_id in group_ids:
        group = class_groups[group_id]
        attempts = 0
        while len(group.member_ids) < campus.class_group_size and attempts < population.size * 4:
            student_id = shuffled_ids[attempts % len(shuffled_ids)]
            attempts += 1
            student = students[student_id]
            if group_id in student.class_group_ids:
                continue
            if len(student.class_group_ids) >= target_memberships + 1:
                continue
            if not _has_schedule_conflict(student_slot_usage[student_id], group.sessions):
                _assign_student_to_group(student_id, group, students, student_slot_usage)

    for student in students:
        if not student.class_group_ids:
            for group in class_groups.values():
                if not _has_schedule_conflict(student_slot_usage[student.agent_id], group.sessions):
                    _assign_student_to_group(
                        student.agent_id,
                        group,
                        students,
                        student_slot_usage,
                    )
                    break

    student_class_slots = {
        student.agent_id: _build_student_class_slots(student.class_group_ids, class_groups)
        for student in students
    }

    event = SocialEventTemplate(
        event_id="thursday_student_night",
        weekday=schedule.thursday_event_weekday,
        start_hour=schedule.thursday_event_start_hour,
        duration_hours=schedule.thursday_event_duration_hours,
        capacity=campus.thursday_event_capacity,
    )

    return CampusDataset(
        students=students,
        class_groups=class_groups,
        households=households,
        events=[event],
        student_class_slots=student_class_slots,
    )


def _create_households(
    population: PopulationConfig,
    campus: CampusConfig,
    rng: random.Random,
) -> dict[str, Household]:
    households: dict[str, Household] = {}
    resident_count = int(population.size * population.dorm_resident_share)
    next_agent_id = 0

    dorm_index = 0
    while next_agent_id < resident_count:
        household_id = f"dorm_{dorm_index}"
        members = list(
            range(
                next_agent_id,
                min(next_agent_id + campus.dorm_group_size, resident_count),
            )
        )
        households[household_id] = Household(
            household_id=household_id,
            residence_type="dorm",
            member_ids=members,
        )
        next_agent_id += len(members)
        dorm_index += 1

    off_campus_index = 0
    while next_agent_id < population.size:
        household_size = max(1, population.off_campus_household_size + rng.choice([-1, 0, 1]))
        members = list(
            range(
                next_agent_id,
                min(next_agent_id + household_size, population.size),
            )
        )
        household_id = f"off_campus_{off_campus_index}"
        households[household_id] = Household(
            household_id=household_id,
            residence_type="off_campus",
            member_ids=members,
        )
        next_agent_id += len(members)
        off_campus_index += 1

    return households


def _create_class_groups(
    campus: CampusConfig,
    schedule: ScheduleTemplate,
    rng: random.Random,
) -> dict[str, ClassGroup]:
    possible_starts = [8, 10, 12, 14, 16]
    groups: dict[str, ClassGroup] = {}
    for index in range(campus.class_group_count):
        sessions: list[ClassSession] = []
        used_slots: set[tuple[int, int]] = set()
        while len(sessions) < schedule.class_sessions_per_group:
            weekday = rng.randint(0, 4)
            start_hour = rng.choice(possible_starts)
            key = (weekday, start_hour)
            if key in used_slots:
                continue
            used_slots.add(key)
            sessions.append(
                ClassSession(
                    weekday=weekday,
                    start_hour=start_hour,
                    duration_hours=schedule.class_session_duration_hours,
                )
            )
        group_id = f"class_{index:03d}"
        groups[group_id] = ClassGroup(group_id=group_id, sessions=sessions)
    return groups


def _assign_student_to_group(
    student_id: int,
    group: ClassGroup,
    students: list[StudentProfile],
    student_slot_usage: dict[int, set[int]],
) -> None:
    student = students[student_id]
    if group.group_id in student.class_group_ids:
        return
    student.class_group_ids.append(group.group_id)
    group.member_ids.append(student_id)
    for session in group.sessions:
        weekly_hour = session.weekday * 24 + session.start_hour
        student_slot_usage[student_id].update(
            weekly_hour + offset for offset in range(session.duration_hours)
        )


def _has_schedule_conflict(used_slots: set[int], sessions: list[ClassSession]) -> bool:
    for session in sessions:
        start = session.weekday * 24 + session.start_hour
        for offset in range(session.duration_hours):
            if start + offset in used_slots:
                return True
    return False


def _build_student_class_slots(
    group_ids: list[str],
    class_groups: dict[str, ClassGroup],
) -> dict[int, str]:
    slots: dict[int, str] = {}
    for group_id in group_ids:
        group = class_groups[group_id]
        for session in group.sessions:
            base_hour = session.weekday * 24 + session.start_hour
            for offset in range(session.duration_hours):
                slots[base_hour + offset] = group_id
    return slots


def _load_from_files(
    population: PopulationConfig,
    campus: CampusConfig,
    schedule: ScheduleTemplate,
    rng: random.Random,
) -> CampusDataset:
    students_path = Path(campus.students_csv or "")
    students_rows = list(csv.DictReader(students_path.read_text().splitlines()))
    class_groups = _create_class_groups(campus, schedule, rng)
    households: dict[str, Household] = {}
    students: list[StudentProfile] = []

    for row in students_rows:
        household_id = row.get("household_id") or f"off_campus_{row['agent_id']}"
        residence_type = row.get("residence_type", "off_campus")
        households.setdefault(
            household_id,
            Household(household_id=household_id, residence_type=residence_type, member_ids=[]),
        )
        agent_id = int(row["agent_id"])
        households[household_id].member_ids.append(agent_id)
        class_ids = [chunk.strip() for chunk in row.get("class_group_ids", "").split("|") if chunk]
        students.append(
            StudentProfile(
                agent_id=agent_id,
                year=int(row.get("year", 1)),
                major=row.get("major", "Informatyka"),
                class_group_ids=class_ids,
                household_id=household_id,
                residence_type=residence_type,
                sociability=float(row.get("sociability", population.mean_sociability)),
                compliance=float(row.get("compliance", population.mean_compliance)),
            )
        )
        for class_id in class_ids:
            if class_id in class_groups:
                class_groups[class_id].member_ids.append(agent_id)

    student_class_slots = {
        student.agent_id: _build_student_class_slots(student.class_group_ids, class_groups)
        for student in students
    }
    event = SocialEventTemplate(
        event_id="thursday_student_night",
        weekday=schedule.thursday_event_weekday,
        start_hour=schedule.thursday_event_start_hour,
        duration_hours=schedule.thursday_event_duration_hours,
        capacity=campus.thursday_event_capacity,
    )
    return CampusDataset(
        students=students,
        class_groups=class_groups,
        households=households,
        events=[event],
        student_class_slots=student_class_slots,
    )
