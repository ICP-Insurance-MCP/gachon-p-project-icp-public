"""반복 관계 찾기(scripts/loops.py). 선은 (피보험자, 피해자, 사고번호)."""
from scripts.loops import find_loops


def members(edges):
    return sorted(find_loops(edges)[0].values())


def test_no_loop_when_people_meet_once():
    assert members([("A", "B", "1"), ("B", "C", "2")]) == []


def test_same_pair_twice_is_loop_of_two():
    assert members([("A", "B", "1"), ("B", "A", "2")]) == [["A", "B"]]


def test_three_people_in_turn_is_loop_of_three():
    assert members([("A", "B", "1"), ("B", "C", "2"), ("C", "A", "3")]) == [["A", "B", "C"]]


def test_loops_joined_by_one_line_are_counted_separately():
    first = [("A", "B", "1"), ("B", "C", "2"), ("C", "A", "3")]
    second = [("X", "Y", "4"), ("Y", "Z", "5"), ("Z", "X", "6")]
    assert members(first + second + [("C", "X", "7")]) == [["A", "B", "C"], ["X", "Y", "Z"]]


def test_two_victims_of_one_accident_meeting_again():
    # 사고 1의 피해자 B·D 가 사고 2에서 다시 만남. 한 번만 걸린 피보험자 A 는 묶음에 들지 않는다
    assert members([("A", "B", "1"), ("A", "D", "1"), ("B", "D", "2")]) == [["B", "D"]]


def test_line_outside_loop_is_not_marked():
    people, line = find_loops([("A", "B", "1"), ("B", "A", "2"), ("A", "H", "3")])
    assert people == {1: ["A", "B"]}
    assert frozenset(("pA", "a3")) not in line and line[frozenset(("pA", "a1"))] == 1
