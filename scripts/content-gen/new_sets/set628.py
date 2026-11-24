import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 628: 팀에서 Git 쓰는 흐름과 브랜치 전략. 근거: docs/research/content_gap_2026-11-19/gap_git.md 필수(팀 흐름·PR 리뷰, 브랜치 전략 비교)
# 개념 퀴즈 중심에, Gitflow 의 hotfix 와 PR 의 squash 병합을 로컬 저장소에서 직접 해 보는 실습 2개를 더한다.

BASE = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/proj /tmp/*.txt
git init -q /tmp/proj && cd /tmp/proj
printf 'app 1.0\\n' > VERSION && git add . && git commit -qm 'release 1.0' && git tag v1.0.0
"""
S1 = BASE + """git switch -q -c develop && printf 'next\\n' > next.txt && git add next.txt && git commit -qm 'start next feature'
git switch -q main
cd /tmp
true"""
S2 = BASE + """git switch -q -c feature/login
for n in 1 2 3; do printf 'step %s\\n' $n >> login.txt; git add login.txt; git commit -qm "wip $n"; done
git switch -q main
cd /tmp
true"""

G = 'git -C /tmp/proj'

b = SetBuilder(628, '팀에서 Git 쓰는 흐름: 기능 브랜치와 PR 리뷰, Gitflow·GitHub flow·트렁크 기반 비교, hotfix 와 squash 병합 해 보기',
               '혼자 쓸 때와 달리 팀에서는 main 을 보호하고, 기능 브랜치에서 작업한 뒤 PR(병합 요청)로 리뷰를 받아 합칩니다. 어떤 브랜치를 언제 만들고 어디로 합치는지는 팀의 브랜치 전략이 정합니다. 대표 전략 세 가지(Gitflow, GitHub flow, 트렁크 기반)를 상황에 맞게 고르고, Gitflow 의 긴급 수정(hotfix)과 PR 의 squash 병합을 직접 해 봅니다.',
               'linux', 'Git', 15, 993, '🤝',
               [{"title": "Pro Git: 브랜치 워크플로", "url": "https://git-scm.com/book/ko/v2/Git-%EB%B8%8C%EB%9E%9C%EC%B9%98-%EB%B8%8C%EB%9E%9C%EC%B9%98-%EC%9B%8C%ED%81%AC%ED%94%8C%EB%A1%9C"}, {"title": "git merge 문서", "url": "https://git-scm.com/docs/git-merge"}], 6)

b.choice('기능 브랜치를 쓰는 이유', '팀에서 main 에 바로 커밋하지 않고 기능 브랜치에서 작업한 뒤 PR 로 합치는 가장 큰 이유는?', 'main 에 들어가기 전에 무엇을 거쳐야 하는지 생각해 보세요.',
         ['main 을 늘 배포할 수 있게 두고 합치기 전에 리뷰·테스트를 거치려고', 'Git 이 main 브랜치에는 커밋을 하루에 한 번만 허용하기 때문에', '브랜치를 많이 만들수록 저장소의 용량이 작아지기 때문에', 'PR 을 거치면 병합 충돌이 절대로 생기지 않기 때문에'], 0,
         '기능 브랜치와 PR 은 main 에 들어가기 전에 리뷰와 자동 테스트를 거치게 해 main 을 늘 쓸 수 있는 상태로 지킵니다. 충돌이 없어지지는 않고, 합치기 전에 드러날 뿐입니다.')

b.choice('리뷰하기 좋은 PR', '리뷰어가 빠르고 정확하게 볼 수 있는 PR 로 가장 알맞은 것은?', '리뷰어가 한 번에 이해해야 하는 양을 생각해 보세요.',
         ['한 가지 목적의 작은 변경과 무엇을 왜 바꿨는지 적은 설명', '여러 기능을 모은 큰 변경과 "작업 내용 반영" 한 줄 설명', '포맷 정리와 기능 수정과 이름 변경을 한데 섞은 변경', '테스트를 빼고 리뷰 뒤에 따로 올리겠다고 적은 변경'], 0,
         'PR 은 한 가지 목적으로 작게 나누고, 무엇을 왜 바꿨는지와 확인 방법을 적어야 리뷰가 빠르고 정확합니다. 포맷 정리처럼 성격이 다른 변경은 따로 올립니다.')

b.choice('Gitflow 가 맞는 팀', '버전을 정해 몇 주마다 출시하고, 출시된 버전의 긴급 수정도 따로 관리해야 하는 팀에 가장 알맞은 전략은?', '정해진 출시 주기와, 이미 나간 버전의 수정을 따로 관리해야 한다는 점에 주목하세요.',
         ['Gitflow(develop·release·hotfix 브랜치를 둠)', 'GitHub flow(main 과 짧은 기능 브랜치만 둠)', '트렁크 기반(모두 main 에 자주 작게 합침)', '브랜치 없이 각자 main 에 바로 커밋하는 방식'], 0,
         'Gitflow 는 develop 에서 개발하고 release 브랜치로 출시를 준비하며, 출시된 main 의 긴급 수정은 hotfix 브랜치로 처리합니다. 정해진 주기로 버전을 내는 제품에 맞고, 수시 배포에는 무겁습니다.')

b.choice('트렁크 기반이 맞는 팀', '하루에도 여러 번 배포하고, 자동 테스트가 탄탄하며, 미완성 기능은 기능 플래그로 숨기는 팀에 가장 알맞은 전략은?', '배포가 매우 잦다면 브랜치를 얼마나 오래 둘 수 있을지 생각해 보세요.',
         ['트렁크 기반(짧은 브랜치를 하루 안에 main 에 합침)', 'Gitflow(develop 에 모았다가 release 로 출시)', '기능마다 몇 달씩 유지하는 장기 기능 브랜치', '배포 환경마다 따로 두는 영구 브랜치 여러 개'], 0,
         '트렁크 기반 개발은 모두가 main(트렁크)에 작은 변경을 자주 합칩니다. 브랜치가 짧아 충돌이 작고, 미완성 기능은 기능 플래그로 숨깁니다. 대신 자동 테스트와 리뷰가 빨라야 합니다.')

b.nt('Gitflow 긴급 수정(hotfix) 해 보기', '`/tmp/proj` 는 Gitflow 를 씁니다. 출시 버전은 `main`(태그 `v1.0.0`), 다음 버전 개발은 `develop` 에서 합니다. 출시된 1.0 에 긴급 버그가 생겼습니다. **main 에서** `hotfix/1.0.1` 브랜치를 만들어 `VERSION` 파일 내용을 `app 1.0.1` 로 바꿔 커밋하고, 그 브랜치를 **main 과 develop 양쪽에** 병합 커밋으로 합친 뒤, main 에 태그 `v1.0.1` 을 다세요. (develop 의 개발 중인 내용은 main 에 들어가면 안 됩니다)',
     'hotfix 는 출시된 쪽에서 갈라져 나와야 develop 의 미완성 기능이 섞이지 않습니다. 병합 커밋을 남기는 옵션을 쓰고, 두 브랜치에 각각 합치세요.',
     "cd /tmp/proj\ngit switch -c hotfix/1.0.1 main\nprintf 'app 1.0.1\\n' > VERSION\ngit commit -am 'fix: hotfix 1.0.1'\ngit switch main && git merge --no-ff -m 'Merge hotfix/1.0.1' hotfix/1.0.1\ngit tag v1.0.1\ngit switch develop && git merge --no-ff -m 'Merge hotfix/1.0.1 into develop' hotfix/1.0.1\n\n# develop 에도 합쳐야 다음 출시에서 같은 버그가 되살아나지 않는다. 다 쓰면 git branch -d hotfix/1.0.1",
     S1, [chk('main 에 수정이 들어갔다', '[ "$(' + G + ' show main:VERSION 2>/dev/null)" = "app 1.0.1" ]'),
          chk('develop 에도 수정이 들어갔다', '[ "$(' + G + ' show develop:VERSION 2>/dev/null)" = "app 1.0.1" ]'),
          chk('main 에 개발 중인 내용이 섞이지 않았다', '! ' + G + ' cat-file -e main:next.txt 2>/dev/null && ' + G + ' cat-file -e develop:next.txt'),
          chk('새 태그가 main 의 마지막 커밋에 있다', '[ "$(' + G + ' rev-parse "v1.0.1^{commit}" 2>/dev/null)" = "$(' + G + ' rev-parse main)" ]'),
          chk('두 브랜치 모두 병합 커밋으로 합쳤다', '[ "$(' + G + ' rev-list --merges --count v1.0.0..main)" -ge 1 ] && [ "$(' + G + ' rev-list --merges --count main..develop)" -ge 1 ]')])

b.nt('PR 을 squash 로 합치기', '`/tmp/proj` 의 `feature/login` 에는 작업 중에 만든 `wip 1`~`wip 3` 커밋이 있습니다. 팀 규칙은 PR 을 **커밋 하나로 합쳐(squash) main 에 넣는 것**입니다. main 에서 feature/login 의 변경을 한 커밋으로 합치고, 커밋 제목을 `feat: add login (#12)` 로 하세요. (병합 커밋을 만들지 않고, wip 커밋도 main 이력에 남기지 않습니다)',
     '병합 명령에 변경을 모아 스테이징만 하는 옵션이 있습니다. 그다음 직접 커밋합니다.',
     "cd /tmp/proj\ngit switch main\ngit merge --squash feature/login\ngit commit -m 'feat: add login (#12)'\ngit log --oneline -3\n\n# GitHub·GitLab 의 'Squash and merge' 버튼이 하는 일이다. 브랜치의 커밋들은 main 에 남지 않으므로 squash 뒤 브랜치는 git branch -D 로 지운다",
     S2, [chk('main 의 새 커밋이 하나다', '[ "$(' + G + ' rev-list --count v1.0.0..main)" = 1 ]'),
          chk('커밋 제목이 맞다', '[ "$(' + G + ' log -1 --format=%s main)" = "feat: add login (#12)" ]'),
          chk('기능 변경이 모두 들어갔다', '[ "$(' + G + ' show main:login.txt 2>/dev/null | wc -l)" = 3 ]'),
          chk('병합 커밋과 wip 커밋이 main 에 없다', '[ "$(' + G + ' rev-list --merges --count main)" = 0 ] && ! ' + G + ' log --format=%s main | grep -q "^wip"')])

b.choice('보호 브랜치', '저장소 설정에서 main 을 보호 브랜치로 지정해 "리뷰 승인 1명 이상, 테스트 통과"를 필수로 걸었습니다. 이때 기대할 수 있는 효과는?', '보호 브랜치는 호스팅 서비스(GitHub·GitLab)가 push 와 병합을 검사하는 기능입니다.',
         ['승인과 테스트를 통과한 PR 만 main 에 병합된다', '로컬 저장소의 main 에도 커밋을 할 수 없게 된다', 'main 에 들어간 커밋이 절대 되돌려지지 않는다', '모든 브랜치의 이름이 자동으로 검사돼 바뀐다'], 0,
         '보호 브랜치는 서버 쪽 규칙이라 직접 push 를 막고, 조건(승인 수, 테스트 통과)을 채운 PR 만 병합하게 합니다. 로컬 커밋은 막지 않으며, 막힌 것은 원격으로 올리는 단계입니다.')

b.fill('PR 을 한 커밋으로', '기능 브랜치의 여러 커밋을 하나로 모아 스테이징만 하고, 커밋은 직접 하려 합니다. 빈칸을 채우세요.', '6번 실습에서 병합 커밋 없이 변경만 모을 때 쓴 옵션을 떠올려 보세요.',
       'git merge --{0} feature/login', ['squash', 'no-ff', 'ff-only', 'abort'], [0],
       '`--squash` 는 변경을 모아 스테이징만 하고 병합 커밋을 만들지 않습니다. `--no-ff` 는 병합 커밋을 꼭 만들고, `--ff-only` 는 앞으로 당길 수 있을 때만 합치며, `--abort` 는 충돌 난 병합을 취소합니다.')

b.order('GitHub flow 로 기능 하나 내보내기', 'GitHub flow 를 쓰는 팀에서 기능 하나를 만들어 배포까지 하려 합니다. **리뷰는 PR 을 만든 뒤에 받고, 병합은 승인 뒤에 한다**는 규칙을 지키는 순서로 놓으세요.', '각 단계가 앞 단계의 결과물을 필요로 하는지 따져 보세요.',
        ['리뷰 승인과 테스트 통과를 확인한다', 'main 에서 기능 브랜치를 만든다', 'main 에 병합하고 배포한다', '커밋하고 기능 브랜치를 push 한다', 'PR 을 만들어 리뷰를 요청한다'], [1, 3, 4, 0, 2],
        '기능 브랜치를 만들고, 커밋해 push 하고, PR 로 리뷰를 요청하고, 승인과 테스트를 확인한 뒤 main 에 합쳐 배포합니다. GitHub flow 는 main 과 짧은 기능 브랜치만 씁니다.')

if __name__ == '__main__':
    preview(b)
