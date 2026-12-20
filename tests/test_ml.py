from agents.resume_agent import analyze
from ml.matching import compare, skills


def test_skills():
    assert skills("JavaScript cpp, k8s, ML") == [
        "C++",
        "JavaScript",
        "Kubernetes",
        "Machine Learning",
    ]


def test_match():
    result = compare("Python", "Required Python. Preferred SQL")
    assert result["coverage"] == 66.7 and result["missing"] == ["SQL"]
    assert result["score"] > compare("Java", "Required Python. Preferred SQL")["score"]
    assert compare("a", "a")["score"] == 0


def test_sections():
    assert (
        analyze("Education\nCollege\nProjects\nAPI", "Engineer", "SQL")["quality"] == 40
    )


def test_sections_end_at_next_heading():
    result = analyze(
        "Education\r\nCollege\r\nTechnical Skills: Git\r\nProjects\r\n- Built a timer.\r\nCertifications\r\nWorkshop",
        "Intern",
        "Git",
    )
    assert result["sections"] == {
        "Education": "College",
        "Skills": "Git",
        "Projects": "- Built a timer.",
        "Certifications": "Workshop",
    }
    assert ". —" not in result["bullet"]
