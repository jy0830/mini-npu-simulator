import json
import time

def normalize_label(label):
    """
    다양한 입력 라벨을 프로그램 내부의 표준 라벨로 정규화한다.

    변환 규칙:
    '+'      -> 'Cross'
    'cross'  -> 'Cross'
    'x'      -> 'X'
    """
    if not isinstance(label, str):
        raise ValueError("label은 문자열이어야 합니다.")

    normalized = label.strip().lower()

    if normalized == "+":
        return "Cross"
    if normalized == "cross":
        return "Cross"
    if normalized == "x":
        return "X"

    raise ValueError(f"지원하지 않는 라벨입니다: {label}")


def mac(pattern, filt):
    """
    pattern과 filt의 위치별 곱셈 결과를 모두 더해 MAC 점수를 반환한다.
    """
    if len(pattern) != len(filt):
        raise ValueError("pattern과 filt의 행 수가 다릅니다.")

    total = 0.0

    for i in range(len(pattern)):
        if len(pattern[i]) != len(filt[i]):
            raise ValueError(f"{i}번째 행의 열 수가 다릅니다.")

        for j in range(len(pattern[i])):
            total += pattern[i][j] * filt[i][j]

    return total


def decide_winner(score_a, score_b, epsilon=1e-9):
    """
    두 점수를 비교해 승자를 판정한다.

    반환값:
    - 'A'
    - 'B'
    - 'UNDECIDED'
    """
    if abs(score_a - score_b) < epsilon:
        return "UNDECIDED"
    elif score_a > score_b:
        return "A"
    else:
        return "B"


def read_matrix_from_console(name, size=3):
    """
    size x size 행렬을 콘솔에서 입력받아 2차원 리스트로 반환한다.
    """
    print(f"{name} ({size}줄 입력, 각 줄에 {size}개의 숫자를 공백으로 구분)")

    matrix = []

    row_index = 0
    while row_index < size:
        line = input(f"{row_index + 1}번째 줄: ").strip()
        parts = line.split()

        if len(parts) != size:
            print(f"입력 형식 오류: 각 줄에 {size}개의 숫자를 공백으로 구분해 입력하세요.")
            continue

        try:
            row = [float(value) for value in parts]
        except ValueError:
            print("입력 형식 오류: 숫자만 입력하세요.")
            continue

        matrix.append(row)
        row_index += 1

    return matrix


def validate_square_matrix(matrix, expected_size=None):
    """
    matrix가 2차원 정사각형 행렬인지 검사한다.
    expected_size가 주어지면 반드시 expected_size x expected_size 여야 한다.
    """
    if not isinstance(matrix, list):
        raise ValueError("행렬은 리스트여야 합니다.")

    if expected_size is not None and len(matrix) != expected_size:
        raise ValueError(
            f"행 수 불일치: 기대 크기={expected_size}, 실제 행 수={len(matrix)}"
        )

    row_count = len(matrix)

    for i, row in enumerate(matrix):
        if not isinstance(row, list):
            raise ValueError(f"{i}번째 행이 리스트가 아닙니다.")

        if expected_size is not None:
            if len(row) != expected_size:
                raise ValueError(
                    f"열 수 불일치: 기대 크기={expected_size}, {i}번째 행의 실제 열 수={len(row)}"
                )
        else:
            if len(row) != row_count:
                raise ValueError(
                    f"정사각형 행렬이 아닙니다: {i}번째 행의 열 수={len(row)}, 행 수={row_count}"
                )

        for j, value in enumerate(row):
            if not isinstance(value, (int, float)):
                raise ValueError(f"숫자가 아닌 값이 있습니다: ({i}, {j}) = {value}")


def extract_size_from_pattern_key(pattern_key):
    """
    'size_5_1' 같은 패턴 키에서 크기 N을 추출한다.
    """
    if not isinstance(pattern_key, str):
        raise ValueError("패턴 키는 문자열이어야 합니다.")

    parts = pattern_key.split("_")

    if len(parts) != 3:
        raise ValueError(f"패턴 키 형식 오류: {pattern_key}")

    if parts[0] != "size":
        raise ValueError(f"패턴 키 형식 오류: {pattern_key}")

    try:
        size = int(parts[1])
    except ValueError:
        raise ValueError(f"패턴 키에서 크기를 추출할 수 없습니다: {pattern_key}")

    return size


def load_filters(filters_data):
    """
    filters 섹션을 읽어 내부 표준 구조로 변환한다.
    """
    if not isinstance(filters_data, dict):
        raise ValueError("filters는 객체(dict)여야 합니다.")

    loaded_filters = {}
    required_sizes = [5, 13, 25]

    for size in required_sizes:
        size_key = f"size_{size}"

        if size_key not in filters_data:
            raise ValueError(f"filters에 {size_key}가 없습니다.")

        size_block = filters_data[size_key]

        if not isinstance(size_block, dict):
            raise ValueError(f"{size_key}의 값은 객체(dict)여야 합니다.")

        normalized_filter_set = {}

        for raw_label, matrix in size_block.items():
            normalized_label = normalize_label(raw_label)
            validate_square_matrix(matrix, expected_size=size)
            normalized_filter_set[normalized_label] = matrix

        if "Cross" not in normalized_filter_set or "X" not in normalized_filter_set:
            raise ValueError(f"{size_key}에는 Cross와 X 필터가 모두 있어야 합니다.")

        loaded_filters[size] = normalized_filter_set

    return loaded_filters


def load_patterns(patterns_data, loaded_filters):
    """
    patterns 섹션을 읽어 케이스 목록으로 변환한다.
    """
    if not isinstance(patterns_data, dict):
        raise ValueError("patterns는 객체(dict)여야 합니다.")

    loaded_patterns = []

    for pattern_id, pattern_info in patterns_data.items():
        case = {
            "id": pattern_id,
            "size": None,
            "input": None,
            "expected": None,
            "status": "READY",
            "reason": ""
        }

        try:
            if not isinstance(pattern_info, dict):
                raise ValueError("패턴 정보는 객체(dict)여야 합니다.")

            if "input" not in pattern_info:
                raise ValueError("input 필드가 없습니다.")

            if "expected" not in pattern_info:
                raise ValueError("expected 필드가 없습니다.")

            size = extract_size_from_pattern_key(pattern_id)
            input_matrix = pattern_info["input"]
            expected_label = normalize_label(pattern_info["expected"])

            validate_square_matrix(input_matrix, expected_size=size)

            if size not in loaded_filters:
                raise ValueError(f"size_{size}에 해당하는 필터가 로드되지 않았습니다.")

            case["size"] = size
            case["input"] = input_matrix
            case["expected"] = expected_label

        except ValueError as e:
            case["status"] = "FAIL"
            case["reason"] = str(e)

        loaded_patterns.append(case)

    return loaded_patterns


def load_data_json(file_path="data.json"):
    """
    data.json 파일을 읽고 필터/패턴을 로드한다.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"파일을 찾을 수 없습니다: {file_path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON 문법 오류: {e}")

    if not isinstance(data, dict):
        raise ValueError("JSON 최상위 구조는 객체(dict)여야 합니다.")

    if "filters" not in data:
        raise ValueError("JSON에 filters 섹션이 없습니다.")

    if "patterns" not in data:
        raise ValueError("JSON에 patterns 섹션이 없습니다.")

    loaded_filters = load_filters(data["filters"])
    loaded_patterns = load_patterns(data["patterns"], loaded_filters)

    return {
        "meta": data.get("meta", {}),
        "filters": loaded_filters,
        "patterns": loaded_patterns
    }


def get_default_3x3_benchmark_data():
    pattern = [
        [1.0, 0.0, 1.0],
        [0.0, 1.0, 0.0],
        [1.0, 0.0, 1.0]
    ]

    filter_cross = [
        [0.0, 1.0, 0.0],
        [1.0, 1.0, 1.0],
        [0.0, 1.0, 0.0]
    ]

    return pattern, filter_cross


def find_ready_pattern_by_size(patterns, size):
    for case in patterns:
        if case["size"] == size and case["status"] == "READY":
            return case["input"]
    return None


def measure_mac_average(pattern, filter_matrix, repeat=10):
    total_time = 0.0

    for _ in range(repeat):
        start_time = time.perf_counter()
        mac(pattern, filter_matrix)
        end_time = time.perf_counter()

        total_time += (end_time - start_time)

    average_ms = (total_time / repeat) * 1000
    return average_ms


def run_performance_analysis(filters=None, patterns=None):
    print()
    print("#----------------------------------------")
    print("# [3] 성능 분석 (평균/10회)")
    print("#----------------------------------------")
    print(f"{'크기(NxN)':<12}{'평균 시간(ms)':<18}{'연산 횟수(N^2)':<15}")
    print("-" * 45)

    # 3x3 기본 측정
    pattern_3, filter_3 = get_default_3x3_benchmark_data()
    avg_3 = measure_mac_average(pattern_3, filter_3, repeat=10)
    print(f"{'3x3':<12}{avg_3:<18.6f}{9:<15}")

    # JSON 데이터 기반 크기별 성능 측정
    if filters is not None and patterns is not None:
        for size in [5, 13, 25]:
            filter_group = filters.get(size, {})
            cross_filter = filter_group.get("Cross")
            ready_pattern = find_ready_pattern_by_size(patterns, size)

            if cross_filter is None or ready_pattern is None:
                print(f"{f'{size}x{size}':<12}{'N/A':<18}{size * size:<15}")
                continue

            avg_time = measure_mac_average(ready_pattern, cross_filter, repeat=10)
            print(f"{f'{size}x{size}':<12}{avg_time:<18.6f}{size * size:<15}")


def run_user_input_mode():
    """
    사용자로부터 3x3 필터 A, 필터 B, 패턴을 입력받아
    MAC 점수와 판정 결과 및 성능 분석을 출력한다.
    """
    print()
    print("#----------------------------------------")
    print("# [1] 필터 입력")
    print("#----------------------------------------")
    filter_a = read_matrix_from_console("필터 A", size=3)
    print()
    filter_b = read_matrix_from_console("필터 B", size=3)

    print()
    print("#----------------------------------------")
    print("# [2] 패턴 입력")
    print("#----------------------------------------")
    pattern = read_matrix_from_console("패턴", size=3)

    score_a = mac(pattern, filter_a)
    score_b = mac(pattern, filter_b)
    result = decide_winner(score_a, score_b)

    print()
    print("#----------------------------------------")
    print("# [3] MAC 결과")
    print("#----------------------------------------")
    print(f"A 점수: {score_a}")
    print(f"B 점수: {score_b}")

    if result == "UNDECIDED":
        print("판정: 판정 불가 (UNDECIDED)")
    else:
        print(f"판정: {result}")

    run_performance_analysis()


def winner_to_label(winner):
    if winner == "A":
        return "Cross"
    if winner == "B":
        return "X"
    return "UNDECIDED"


def analyze_pattern_case(case, loaded_filters):
    size = case["size"]
    pattern = case["input"]
    expected = case["expected"]

    cross_filter = loaded_filters[size]["Cross"]
    x_filter = loaded_filters[size]["X"]

    cross_score = mac(pattern, cross_filter)
    x_score = mac(pattern, x_filter)

    winner = decide_winner(cross_score, x_score)
    predicted = winner_to_label(winner)

    result = "PASS" if predicted == expected else "FAIL"

    return {
        "id": case["id"],
        "size": size,
        "cross_score": cross_score,
        "x_score": x_score,
        "predicted": predicted,
        "expected": expected,
        "result": result
    }


def run_json_analysis_mode(file_path="data.json"):
    """
    data.json을 분석하여 필터 로드, 패턴 판정, 성능 분석, 결과 요약을 출력한다.
    """
    print()
    try:
        data = load_data_json(file_path)
    except Exception as e:
        print(f"JSON 로드 실패: {e}")
        return

    print("#----------------------------------------")
    print("# [1] 필터 로드")
    print("#----------------------------------------")
    for size in sorted(data["filters"].keys()):
        print(f"✓ size_{size} 필터 로드 완료 (Cross, X)")

    print()
    print("#----------------------------------------")
    print("# [2] 패턴 분석")
    print("#----------------------------------------")

    total_count = 0
    pass_count = 0
    fail_count = 0
    failed_cases = []

    for case in data["patterns"]:
        total_count += 1
        print(f"--- {case['id']} ---")

        if case["status"] != "READY":
            print(f"FAIL | reason: {case['reason']}")
            fail_count += 1
            failed_cases.append((case["id"], case["reason"]))
            print()
            continue

        try:
            analysis = analyze_pattern_case(case, data["filters"])

            print(f"Cross 점수: {analysis['cross_score']}")
            print(f"X 점수: {analysis['x_score']}")
            print(
                f"판정: {analysis['predicted']} | "
                f"expected: {analysis['expected']} | "
                f"{analysis['result']}"
            )

            if analysis["result"] == "PASS":
                pass_count += 1
            else:
                fail_count += 1
                failed_cases.append(
                    (
                        analysis["id"],
                        f"예측={analysis['predicted']}, expected={analysis['expected']}"
                    )
                )

        except Exception as e:
            print(f"FAIL | reason: 분석 중 오류 발생 - {e}")
            fail_count += 1
            failed_cases.append((case["id"], f"분석 중 오류 발생 - {e}"))

        print()

    run_performance_analysis(data["filters"], data["patterns"])

    print()
    print("#----------------------------------------")
    print("# [4] 결과 요약")
    print("#----------------------------------------")
    print(f"총 테스트: {total_count}개")
    print(f"통과: {pass_count}개")
    print(f"실패: {fail_count}개")

    if failed_cases:
        print()
        print("실패 케이스:")
        for case_id, reason in failed_cases:
            print(f"- {case_id}: {reason}")


def main():
    print("=== Mini NPU Simulator ===")
    print()
    print("[모드 선택]")
    print("1. 사용자 입력 (3x3)")
    print("2. data.json 분석")
    print()

    while True:
        choice = input("선택: ").strip()
        if choice == "1":
            run_user_input_mode()
            break
        elif choice == "2":
            run_json_analysis_mode("data.json")
            break
        else:
            print("올바른 번호를 입력하세요 (1 또는 2).")


if __name__ == "__main__":
    main()