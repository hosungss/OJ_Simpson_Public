"""O.J. Simpson 사건 온톨로지의 TBox, 초기 ABox 및 SWRL 규칙.

이 모듈은 클래스 계층과 과제에서 요구한 객체·데이터 속성을 선언한다.
또한 3단계에서 요구한 개체와 직접 주장하는 초기 사실을 생성한다.
마지막으로 4단계의 용의자 및 합리적 의심 추론 규칙을 주입한다.
"""

import os

import owlready2
from owlready2 import (
    DataProperty,
    Imp,
    ObjectProperty,
    SymmetricProperty,
    Thing,
    TransitiveProperty,
    get_ontology,
    sync_reasoner_hermit,
    sync_reasoner_pellet,
)


onto_iri = "http://OJS.trial"
onto = get_ontology(onto_iri)


with onto:
    class Person(Thing):
        """사건에 참여하거나 관련된 사람의 상위 클래스."""


    class Defendant(Person):
        """형사 또는 민사 절차에서 피고인 역할을 갖는 사람."""


    class Victim(Person):
        """범죄 사건의 피해자 역할을 갖는 사람."""


    class Detective(Person):
        """사건 수사에 참여한 형사 역할을 갖는 사람."""


    class Evidence(Thing):
        """재판이나 수사에서 사용되는 증거의 상위 클래스."""


    class LegalCase(Thing):
        """형사·민사 재판을 포괄하는 법적 사건의 상위 클래스."""


    class marriedTo(ObjectProperty, SymmetricProperty):
        """두 사람 사이의 대칭적인 혼인 관계."""

        domain = [Person]
        range = [Person]


    class precededBy(ObjectProperty, TransitiveProperty):
        """법적 사건 사이의 추이적인 선행 관계."""

        domain = [LegalCase]
        range = [LegalCase]


    class foundBy(ObjectProperty):
        """증거와 그 증거를 발견한 형사를 연결한다."""

        domain = [Evidence]
        range = [Detective]


    class isSuspectIn(ObjectProperty):
        """한 인물과 그 인물이 용의자인 법적 사건을 연결한다."""

        domain = [Person]
        range = [LegalCase]


    class hasBloodAtScene(DataProperty):
        """인물의 혈흔이 사건 현장에서 확인되었는지 나타낸다."""

        domain = [Person]
        range = [bool]


    class hasContamination(DataProperty):
        """증거의 오염 수준 또는 상태를 문자열로 기록한다."""

        domain = [Evidence]
        range = [str]


    class hasPerjury(DataProperty):
        """형사의 위증 여부를 불리언 값으로 기록한다."""

        domain = [Detective]
        range = [bool]


    class hasReasonableDoubt(DataProperty):
        """법적 사건에 존재하는 합리적 의심의 수준을 기록한다."""

        domain = [LegalCase]
        range = [str]


TBOX_CLASSES = (
    Person,
    Defendant,
    Victim,
    Detective,
    Evidence,
    LegalCase,
)

TBOX_PROPERTIES = (
    marriedTo,
    precededBy,
    foundBy,
    isSuspectIn,
    hasBloodAtScene,
    hasContamination,
    hasPerjury,
    hasReasonableDoubt,
)


with onto:
    OJ_Simpson = Defendant("OJ_Simpson")
    Nicole_Brown = Victim("Nicole_Brown")
    Mark_Fuhrman = Detective("Mark_Fuhrman")
    Bloody_Gloves = Evidence("Bloody_Gloves")

    # 현재 과제의 최소 TBox에서는 Event가 정의되지 않았으므로,
    # precededBy 체인에 참여하는 세 개체를 LegalCase로 생성한다.
    Criminal_Trial = LegalCase("Criminal_Trial")
    LA_Riots = LegalCase("LA_Riots")
    Rodney_King = LegalCase("Rodney_King")
    Murder_1994 = LegalCase("Murder_1994")

    OJ_Simpson.hasBloodAtScene = [True]

    # 역방향은 대칭 속성 추론으로 생성해야 하므로 Nicole 측에는 입력하지 않는다.
    OJ_Simpson.marriedTo = [Nicole_Brown]

    Criminal_Trial.precededBy = [LA_Riots]
    LA_Riots.precededBy = [Rodney_King]

    Bloody_Gloves.hasContamination = ["HIGH"]
    Bloody_Gloves.foundBy = [Mark_Fuhrman]
    Mark_Fuhrman.hasPerjury = [True]


ABOX_INDIVIDUALS = (
    OJ_Simpson,
    Nicole_Brown,
    Mark_Fuhrman,
    Bloody_Gloves,
    Criminal_Trial,
    LA_Riots,
    Rodney_King,
    Murder_1994,
)


with onto:
    rule_r1 = Imp()
    rule_r1.set_as_rule(
        "Defendant(?p), hasBloodAtScene(?p, true) "
        "-> isSuspectIn(?p, Murder_1994)"
    )

    rule_r4 = Imp()
    rule_r4.set_as_rule(
        'Evidence(?e), hasContamination(?e, "HIGH"), '
        "foundBy(?e, ?d), Detective(?d), hasPerjury(?d, true) "
        '-> hasReasonableDoubt(Criminal_Trial, "SIGNIFICANT")'
    )


SWRL_RULES = (rule_r1, rule_r4)


def print_class_hierarchy() -> None:
    """이번 단계에서 선언한 클래스와 직접 상위 클래스를 출력한다."""

    for ontology_class in TBOX_CLASSES:
        direct_parents = [parent.name for parent in ontology_class.is_a]
        print(f"{ontology_class.name}: {direct_parents}")


def print_asserted_facts() -> None:
    """추론 전에 직접 입력한 핵심 ABox 사실을 출력한다."""

    print("OJ_Simpson.hasBloodAtScene:", OJ_Simpson.hasBloodAtScene)
    print("OJ_Simpson.marriedTo:", OJ_Simpson.marriedTo)
    print("Criminal_Trial.precededBy:", Criminal_Trial.precededBy)
    print("LA_Riots.precededBy:", LA_Riots.precededBy)
    print("Bloody_Gloves.hasContamination:", Bloody_Gloves.hasContamination)
    print("Bloody_Gloves.foundBy:", Bloody_Gloves.foundBy)
    print("Mark_Fuhrman.hasPerjury:", Mark_Fuhrman.hasPerjury)


def print_swrl_rules() -> None:
    """온톨로지에 주입한 SWRL 규칙을 출력한다."""

    print("R1:", rule_r1)
    print("R4:", rule_r4)


def _individual_names(individuals: list[Thing]) -> list[str]:
    """개체 목록을 검증 출력에 적합한 이름 목록으로 변환한다."""

    return [individual.name for individual in individuals]


def _pellet_java_executable() -> str:
    """Pellet 실행에 사용할 최신 Java 실행 파일을 선택한다."""

    configured_java = os.environ.get("OWLREADY2_PELLET_JAVA")
    if configured_java:
        return configured_java

    homebrew_java = "/opt/homebrew/opt/openjdk/bin/java"
    if os.path.isfile(homebrew_java):
        return homebrew_java

    return owlready2.JAVA_EXE


def run_reasoners_and_print_results() -> None:
    """HermiT 추론을 실행하고 과제의 네 가지 추론 결과를 검증한다.

    Owlready2의 HermiT 인터페이스는 추론된 객체 속성값은 파이썬으로
    가져올 수 있지만 추론된 데이터 속성값은 가져오지 못한다. 따라서
    1~3번은 HermiT 직후 검증하고, R4의 문자열 결과만 Pellet으로
    구체화하여 4번에서 검증한다.
    """

    print("\n=== 5단계: HermiT 추론 결과 ===")
    with onto:
        sync_reasoner_hermit(infer_property_values=True, debug=0)

    nicole_spouses = _individual_names(Nicole_Brown.marriedTo)
    criminal_trial_successors = _individual_names(Criminal_Trial.precededBy)
    oj_suspect_cases = _individual_names(OJ_Simpson.isSuspectIn)

    print(
        "1. 대칭성 검증:",
        OJ_Simpson in Nicole_Brown.marriedTo,
        "| Nicole_Brown.marriedTo =",
        nicole_spouses,
    )
    print(
        "2. 추이성 검증:",
        Rodney_King in Criminal_Trial.precededBy,
        "| Criminal_Trial.precededBy =",
        criminal_trial_successors,
    )
    print(
        "3. R1 용의자 규칙 검증:",
        Murder_1994 in OJ_Simpson.isSuspectIn,
        "| OJ_Simpson.isSuspectIn =",
        oj_suspect_cases,
    )

    print("\n=== R4 데이터 속성 결과 구체화(Pellet 보조) ===")
    original_java_exe = owlready2.JAVA_EXE
    owlready2.JAVA_EXE = _pellet_java_executable()
    try:
        with onto:
            sync_reasoner_pellet(
                infer_property_values=True,
                infer_data_property_values=True,
                debug=0,
            )
    finally:
        owlready2.JAVA_EXE = original_java_exe

    print(
        "4. R4 합리적 의심 규칙 검증:",
        "SIGNIFICANT" in Criminal_Trial.hasReasonableDoubt,
        "| Criminal_Trial.hasReasonableDoubt =",
        list(Criminal_Trial.hasReasonableDoubt),
    )


if __name__ == "__main__":
    print_class_hierarchy()
    print_asserted_facts()
    print_swrl_rules()
    run_reasoners_and_print_results()
