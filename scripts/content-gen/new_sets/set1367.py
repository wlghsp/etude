import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1367: 배포 파이프라인 단원 155(CI/CD 기초) 쉬운 실습 — 퀴즈 82(GitOps 와 k8s 위의 CI/CD) 바로 뒤에 둔다.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니".
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 82 에서 배운 "merge 가 배포, revert 가 롤백", "Git 이 원하는 상태", pull 방식(Argo CD)을
#   진짜 git 저장소로 손으로 해 본다.
# 샌드박스 linux: git 은 있고 Argo CD·kubectl·kustomize 는 없다. GitOps 저장소는 진짜 git 저장소로 만들고 argocd 출력은 실제 형식을 흉내 낸 파일로 준다
#   (1232 와 같은 방식). 생성·채점은 perl(이미지 기본)로 한다. 값·앱 이름·커밋 순서는 실행마다 무작위, 정답·기대 해시는 /var/tmp/.lab_* 에 둔다(위협 모델 안).
# 겹침 점검: 분야 전체 실습 제목(64·93·116·1220·1223·1041·1109·1125·1221·1224·1232 등)과 new_sets·migrations 를
#   "git revert", "targetRevision", "Sync Revision", "newTag", "overlay", "승격", "되돌리" 로 grep 했다.
#   - 1232(GitOps 드리프트, 단원 158): Synced+Degraded 고르기, 커밋된 상태와 실제 상태 비교, HPA replicas 빼기, 핫픽스를 저장소에 남기기, sync 실패 고치기.
#     여기서는 실제 상태 비교·드리프트를 다루지 않는다. 대신 "마지막 sync 이후 어떤 커밋이 반영될지", "staging 에서 검수한 태그를 prod 로 승격하는 커밋",
#     "문제 커밋만 git revert 로 롤백", "Application 이 보는 브랜치(리비전) 고치기" 처럼 저장소 쪽 기본 동작만 다룬다.
#   - 1220(파이프라인 손으로 만들기): 바뀐 경로로 빌드할 서비스 고르기(git diff --name-only). 1번은 빌드가 아니라 sync 대상 커밋을 git log 경로 제한으로 고른다.
#   - 1041·1109(레지스트리 태그 승격·이동 태그): 레지스트리에서 이미지 태그를 옮긴다. 2번은 이미지를 건드리지 않고 저장소의 prod overlay 태그를 커밋으로 바꾼다.
#   - Git 분야 626·640(git revert 일반), k8s 분야 647·667·730·792(Kustomize overlay·newTag 를 kubectl/kustomize 로): 같은 명령이지만
#     여기서는 GitOps 맥락(롤백 = revert 커밋, 뒤의 커밋은 남김)과 텍스트 편집 + 커밋만 쓴다. kustomize 렌더링은 다루지 않는다.
# 사실 확인(2026-12-16, argo-cd 원본): server/application/application.go 의 Rollback 은 자동 sync 가 켜져 있으면
#   "rollback cannot be initiated when auto-sync is enabled" 로 거부한다(stable 3.6.7 은 무조건, master 는 rollback-aware 옵션을 켠 경우만 예외라 '기본 설정에서' 로 적었다).
#   cmd/argocd/commands/app.go 는 자동 sync 가 꺼진 앱의 Sync Policy 를 "Manual" 로 찍는다(stable·master 모두. 예전 버전은 <none>).


def pl(src):
    return 'perl -e "$(echo ' + base64.b64encode(src.encode()).decode() + ' | base64 -d)"'


R = "/srv/gitops"
PREP = ("rm -rf /srv/gitops /srv/live /root/*.txt /var/tmp/.lab*; mkdir -p /srv/live; "
        "git config --global user.name 'ops' && git config --global user.email 'ops@example.com' && git config --global init.defaultBranch main")

LIB = r'''
use strict; use warnings; use Digest::SHA qw(sha256_hex);
our $R = '/srv/gitops';
our @NAMES = qw(web api cart search auth billing worker notify);
our @APPS;
our $N = 0;
sub rnd { int(rand($_[0])) }
sub shuffled { my @a = @_; for (my $i = $#a; $i > 0; $i--) { my $j = rnd($i + 1); @a[$i, $j] = @a[$j, $i] } @a }
sub git { system('git', '-C', $R, @_) == 0 or die "git @_\n" }
sub gitout { open(my $p, '-|', 'git', '-C', $R, @_) or die; local $/; my $o = <$p>; close $p; $o = '' unless defined $o; $o =~ s/\s+\z//; $o }
sub w { my ($p, $t) = @_; (my $d = $p) =~ s{/[^/]+$}{}; system('mkdir', '-p', $d); open(my $f, '>', $p) or die "$p\n"; print $f $t; close $f }
sub wa { my ($p, $t) = @_; open(my $f, '>>', $p) or die "$p\n"; print $f $t; close $f }
sub tagv { sprintf('1.%d.%d', 2 + rnd(7), rnd(9)) }
sub bump { my @p = split /\./, $_[0]; $p[2] += 1 + rnd(3); join '.', @p }
sub kz { my ($env, $t) = @_;
  my $s = "apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nnamespace: shop-$env\nresources:\n  - ../../base\nimages:\n";
  $s .= "  - name: registry.example.com/shop/$_\n    newTag: $t->{$_}\n" for @APPS; $s }
sub basedep { my ($a, $mem) = @_;
  "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: $a\nspec:\n  replicas: 2\n  selector:\n    matchLabels:\n      app: $a\n  template:\n    metadata:\n      labels:\n        app: $a\n"
  . "    spec:\n      containers:\n        - name: $a\n          image: registry.example.com/shop/$a\n          resources:\n            limits:\n              memory: ${mem}Mi\n" }
sub appdef { my ($env, $rev, $path) = @_;
  my $s = "apiVersion: argoproj.io/v1alpha1\nkind: Application\nmetadata:\n  name: shop-$env\n  namespace: argocd\nspec:\n  project: default\n  source:\n"
  . "    repoURL: https://git.example.com/ops/shop-gitops.git\n    targetRevision: $rev\n    path: $path\n  destination:\n    server: https://kubernetes.default.svc\n    namespace: shop-$env\n";
  $s .= "  syncPolicy:\n    automated:\n      prune: true\n      selfHeal: true\n" if $env eq 'staging'; $s }
sub commit { my ($msg) = @_; $N++; local $ENV{GIT_AUTHOR_DATE} = sprintf('@%d +0900', 1797300000 + $N * 2400 + rnd(600)); local $ENV{GIT_COMMITTER_DATE} = $ENV{GIT_AUTHOR_DATE};
  git('add', '-A'); git('commit', '-q', '-m', $msg); gitout('rev-parse', 'HEAD') }
our (%ST, %PR, %MEM);
sub init_repo { my ($prodrev, $prodpath) = @_;
  mkdir $R; git('init', '-q', '-b', 'main');
  w("$R/README.md", "# shop GitOps 저장소\n\nArgo CD 앱 shop-staging 은 envs/staging 을, shop-prod 는 envs/prod 를 kustomize 로 렌더링해 클러스터에 맞춘다.\n"
    . "두 overlay 모두 ../../base 를 불러오고, 환경마다 다른 것은 이미지 태그(newTag)와 네임스페이스다.\n");
  w("$R/base/$_.yaml", basedep($_, $MEM{$_})) for @APPS;
  w("$R/base/kustomization.yaml", "apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nresources:\n" . join('', map { "  - $_.yaml\n" } @APPS));
  w("$R/envs/staging/kustomization.yaml", kz('staging', \%ST)); w("$R/envs/prod/kustomization.yaml", kz('prod', \%PR));
  w("$R/argocd/shop-staging.yaml", appdef('staging', 'main', 'envs/staging'));
  w("$R/argocd/shop-prod.yaml", appdef('prod', $prodrev || 'main', $prodpath || 'envs/prod'));
  commit('shop: 첫 구성') }
sub setup_apps { @APPS = (shuffled(@NAMES))[0 .. 2]; for (@APPS) { $PR{$_} = tagv(); $ST{$_} = $PR{$_}; $MEM{$_} = (256, 384, 512)[rnd(3)] } }
# 커밋 종류별로 한 커밋을 만든다. 돌려주는 값: prod 렌더 결과가 바뀌는가
sub change { my ($k, $a) = @_; $a = $APPS[rnd(3)] unless defined $a;
  if ($k eq 'prod') { $PR{$a} = bump($PR{$a}); w("$R/envs/prod/kustomization.yaml", kz('prod', \%PR)); return (commit("prod: $a 이미지 올림 ($PR{$a})"), 1) }
  if ($k eq 'staging') { $ST{$a} = bump($ST{$a}); $ST{$a} = bump($ST{$a}) if $ST{$a} eq $PR{$a}; w("$R/envs/staging/kustomization.yaml", kz('staging', \%ST)); return (commit("staging: $a 이미지 올림 ($ST{$a})"), 0) }
  if ($k eq 'base') { $MEM{$a} += 128; w("$R/base/$a.yaml", basedep($a, $MEM{$a})); return (commit("$a: 메모리 한도를 $MEM{$a}Mi 로 늘림"), 1) }
  if ($k eq 'docs') { wa("$R/README.md", ('', "\n배포 순서: staging 에 먼저 올리고 검수가 끝나면 같은 태그를 prod 에 올린다.\n", "\n롤백은 문제 커밋을 git revert 한 커밋으로 한다.\n", "\nprod 는 자동 sync 를 끄고 사람이 sync 한다.\n")[1 + rnd(3)]);
    return (commit('docs: 배포 메모 보강'), 0) }
  die }
sub save { my ($p, $t) = @_; w($p, $t) }
'''

# ---------------------------------------------------------------- 1. 지금 sync 하면 prod 에 반영될 커밋
GEN1 = LIB + r'''
setup_apps(); init_repo();
change(('staging', 'docs', 'prod')[rnd(3)]) for 1 .. 1 + rnd(2);
my ($rev) = change('prod');
my @kinds = shuffled('prod', 'staging', 'docs', 'base', ('prod', 'staging', 'docs', 'base')[rnd(4)], ('staging', 'docs')[rnd(2)]);
my @ans;
for my $k (@kinds) { my ($h, $hit) = change($k); push @ans, $h if $hit }
my $head = gitout('rev-parse', 'HEAD');
w('/srv/live/app-get.txt',
  "Name:               argocd/shop-prod\nProject:            default\nServer:             https://kubernetes.default.svc\nNamespace:          shop-prod\n"
  . "URL:                https://argocd.example.com/applications/shop-prod\nRepo:               https://git.example.com/ops/shop-gitops.git\nTarget:             main\nPath:               envs/prod\n"
  . "SyncWindow:         Sync Allowed\nSync Policy:        Manual\nSync Status:        OutOfSync from main (" . substr($head, 0, 7) . ")\nHealth Status:      Healthy\n\n"
  . "Operation:          Sync\nSync Revision:      $rev\nPhase:              Succeeded\nStart:              2026-12-15 10:02:11 +0900 KST\nFinished:           2026-12-15 10:02:15 +0900 KST\n"
  . "Duration:           4s\nMessage:            successfully synced (all tasks run)\n");
save('/var/tmp/.lab_answer', join('', map { "$_\n" } @ans));
'''
S1 = PREP + "; " + pl(GEN1)

C1 = pl(r'''
open(my $a, '<', '/var/tmp/.lab_answer') or exit 1; my @e = grep { /\S/ } map { s/\s+//gr } <$a>;
open(my $f, '<', '/root/pending.txt') or exit 1; my (%seen, $n); $n = 0;
while (<$f>) { next unless /\S/; my ($h) = split; $h = lc $h; exit 1 unless $h =~ /^[0-9a-f]{7,40}$/;
  my @m = grep { index($_, $h) == 0 } @e; exit 1 unless @m == 1; exit 1 if $seen{$m[0]}++; $n++ }
exit(@e && $n == @e ? 0 : 1);
''')

# 커밋 문제 공통 체크: 작업 폴더가 깨끗하고, 원래 커밋 위에 새 커밋을 쌓았고(이력 고쳐 쓰기 없음), 바뀐 파일이 정해진 것뿐이다
COMMITTED = (f"[ -s /var/tmp/.lab_orig ] && o=$(cat /var/tmp/.lab_orig) && [ -z \"$(git -C {R} status --porcelain)\" ] && "
             f"[ \"$(git -C {R} rev-parse HEAD)\" != \"$o\" ] && git -C {R} merge-base --is-ancestor $o HEAD && "
             f"[ \"$(git -C {R} diff --name-only $o HEAD | sort | tr '\\n' ' ')\" = \"$(sort /var/tmp/.lab_files | tr '\\n' ' ')\" ]")
# 커밋된 파일 내용이 기대와 같다(/var/tmp/.lab_exp: 경로 해시)
C_EXP = (f"[ -s /var/tmp/.lab_exp ] && while read -r p h; do [ \"$(git -C {R} show HEAD:$p 2>/dev/null | sha256sum | cut -d' ' -f1)\" = \"$h\" ] || exit 1; done < /var/tmp/.lab_exp")

# ---------------------------------------------------------------- 2. staging 에서 검수한 태그를 prod 로 승격
GEN2 = LIB + r'''
setup_apps(); init_repo();
change('prod', $_) for @APPS;
change('docs');
for my $a (@APPS) { $ST{$a} = bump($PR{$a}) }
w("$R/envs/staging/kustomization.yaml", kz('staging', \%ST)); commit('staging: 이번 주 릴리스 후보 올림');
my @pass = (shuffled(@APPS))[0 .. rnd(2)];
my %ok = map { $_ => 1 } @pass;
my @why = ('결제 화면에서 500 오류', '로그인 뒤 빈 화면', '응답 시간 p95 가 2배', '주문 목록 정렬이 틀림');
my $rep = "# staging 검수 결과 (2026-12-15, QA)\nAPP       TAG       RESULT  NOTE\n";
$rep .= sprintf("%-9s %-9s %-7s %s\n", $_, $ST{$_}, $ok{$_} ? 'PASS' : 'FAIL', $ok{$_} ? '-' : $why[rnd(4)]) for @APPS;
w('/srv/live/staging-qa.txt', $rep);
my %exp = %PR; $exp{$_} = $ST{$_} for @pass;
save('/var/tmp/.lab_exp', 'envs/prod/kustomization.yaml ' . sha256_hex(kz('prod', \%exp)) . "\n");
save('/var/tmp/.lab_files', "envs/prod/kustomization.yaml\n");
save('/var/tmp/.lab_orig', gitout('rev-parse', 'HEAD') . "\n");
'''
S2 = PREP + "; " + pl(GEN2)

# ---------------------------------------------------------------- 3. 문제 커밋만 git revert 로 롤백
GEN3 = LIB + r'''
setup_apps(); init_repo();
change(('staging', 'docs')[rnd(2)]) for 1 .. 1 + rnd(2);
my ($bb, $cc) = ($APPS[0], $APPS[2]); ($bb, $cc) = ($cc, $bb) if rnd(2);  # 둘은 overlay 에서 붙어 있지 않다(revert 가 충돌 없이 된다)
my ($bad) = change('prod', $bb); my $badtag = $PR{$bb};
my @after = shuffled('staging', 'docs', 'base');
splice(@after, rnd(3), 0, 'prodc');
for my $k (@after) { if ($k eq 'prodc') { change('prod', $cc) } else { change($k, $k eq 'base' ? $APPS[1] : undef) } }
my $orig = gitout('rev-parse', 'HEAD');
gitout('revert', '--no-edit', $bad); my $tree = gitout('rev-parse', 'HEAD^{tree}'); git('reset', '-q', '--hard', $orig);
system("git -C $R reflog expire --expire=now --all; git -C $R gc -q --prune=now 2>/dev/null");
w('/srv/live/incident.txt',
  "[장애 기록] 어제 prod 의 $bb 이미지를 올린 뒤(새 태그: $badtag)부터 $bb 의 5xx 오류가 늘었습니다.\n"
  . "- 그 뒤로 저장소 main 에 다른 커밋이 몇 개 더 들어갔고, 그 변경들은 문제가 없어 그대로 두어야 합니다.\n"
  . "- prod 는 Argo CD 앱 shop-prod 가 main 의 envs/prod 를 보고 맞춥니다.\n");
save('/var/tmp/.lab_tree', "$tree\n");
save('/var/tmp/.lab_orig', "$orig\n");
'''
S3 = PREP + "; " + pl(GEN3)
C3 = f"[ -s /var/tmp/.lab_tree ] && [ \"$(git -C {R} rev-parse 'HEAD^{{tree}}')\" = \"$(cat /var/tmp/.lab_tree)\" ]"
C3_HIST = (f"[ -s /var/tmp/.lab_orig ] && o=$(cat /var/tmp/.lab_orig) && [ -z \"$(git -C {R} status --porcelain)\" ] && "
           f"[ \"$(git -C {R} rev-parse HEAD)\" != \"$o\" ] && git -C {R} merge-base --is-ancestor $o HEAD")

# ---------------------------------------------------------------- 4. Application 이 보는 브랜치(리비전) 고치기
GEN4 = LIB + r'''
setup_apps();
my $kind = rnd(2);   # 0: 옛 브랜치, 1: 옛 태그
my $wrev = $kind ? ('v2026.10.1', 'v2026.11.0', 'release-1.4')[rnd(3)] : ('release-2026.10', 'staging', 'hotfix-1102')[rnd(3)];
init_repo($wrev, 'envs/prod');
change(('staging', 'docs')[rnd(2)]);
git($kind ? 'tag' : 'branch', $wrev);
my $synced = gitout('rev-parse', 'HEAD');
change('prod', $_) for @APPS;
change('docs');
my ($tgt, $pth) = ($wrev, 'envs/prod');
w('/srv/live/app-get.txt',
  "Name:               argocd/shop-prod\nProject:            default\nServer:             https://kubernetes.default.svc\nNamespace:          shop-prod\n"
  . "URL:                https://argocd.example.com/applications/shop-prod\nRepo:               https://git.example.com/ops/shop-gitops.git\nTarget:             $tgt\nPath:               $pth\n"
  . "SyncWindow:         Sync Allowed\nSync Policy:        Manual\nSync Status:        Synced to $tgt (" . substr($synced, 0, 7) . ")\nHealth Status:      Healthy\n");
save('/var/tmp/.lab_exp', 'argocd/shop-prod.yaml ' . sha256_hex(appdef('prod', 'main', 'envs/prod')) . "\n");
save('/var/tmp/.lab_files', "argocd/shop-prod.yaml\n");
save('/var/tmp/.lab_orig', gitout('rev-parse', 'HEAD') . "\n");
'''
S4 = PREP + "; " + pl(GEN4)


b = SetBuilder(1367, 'GitOps 손으로 해 보기: 다음 sync 에 반영될 커밋, staging 태그를 prod 로 승격, revert 로 롤백, Application 이 보는 브랜치(리비전)',
               '앞 퀴즈에서 본 "Git 이 원하는 상태, merge 가 배포, revert 가 롤백" 을 진짜 git 으로 만든 GitOps 저장소에서 직접 해 봅니다. '
               '마지막 sync 이후 어떤 커밋이 운영에 반영될지 고르고, 검수한 태그를 커밋으로 운영에 올리고, 문제 커밋만 revert 로 되돌리고, Argo CD 앱이 엉뚱한 브랜치(리비전)를 보는 것을 고칩니다.',
               'linux', '배포 파이프라인', 155, 134, '🔄',
               [{"title": "Argo CD: Core Concepts", "url": "https://argo-cd.readthedocs.io/en/stable/core_concepts/"},
                {"title": "Argo CD: Declarative Setup(Application)", "url": "https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/"},
                {"title": "Argo CD: argocd app rollback", "url": "https://argo-cd.readthedocs.io/en/stable/user-guide/commands/argocd_app_rollback/"},
                {"title": "Git: git revert", "url": "https://git-scm.com/docs/git-revert"},
                {"title": "Kustomize: images", "url": "https://kubectl.docs.kubernetes.io/references/kustomize/kustomization/images/"}], 1367)
b.use_case = 'GitOps 로 배포하는 팀에서 무엇이 운영에 나갈지 저장소로 확인하고, 배포·승격·롤백을 클러스터가 아니라 커밋으로 할 때 써요.'

NOTE = '이 연습 서버에는 Argo CD 와 kubectl 이 없어서, 그 출력은 `/srv/live/` 에 파일로 받아 두었습니다.'
LAYOUT = (f'저장소 `{R}` 은 이렇게 생겼습니다: `base/`(모든 환경 공통 매니페스트), `envs/staging/`·`envs/prod/`(환경별 overlay, `kustomization.yaml` 의 `newTag` 가 이미지 태그), '
          '`argocd/`(Argo CD 앱 정의).')
COMMIT_RULES = '- 이미 있는 커밋을 고쳐 쓰지 말고 새 커밋을 더한다. 커밋하지 않은 변경이 남지 않게 한다'

# 1
b.nt('지금 sync 하면 운영에 반영될 커밋 고르기',
     f'{LAYOUT}\n\n운영 앱 `shop-prod` 는 자동 sync 를 꺼 두고, 사람이 sync 할 때만 반영합니다. `/srv/live/app-get.txt` 는 `argocd app get shop-prod` 출력입니다. {NOTE}\n\n'
     '`Sync Revision` 은 마지막으로 sync 한 커밋입니다. 그 뒤 `main` 에 쌓인 커밋 가운데 **지금 sync 하면 운영(prod)에 실제로 바뀌는 것이 있는 커밋**의 해시를 한 줄에 하나씩 `/root/pending.txt` 에 적으세요.\n\n'
     '- `envs/prod` 는 `../../base` 를 불러오므로 `base/` 를 바꾼 커밋도 운영을 바꿉니다\n'
     '- staging 만 바꾼 커밋, 문서만 바꾼 커밋은 운영을 바꾸지 않습니다\n'
     '- 해시는 앞 7자리 이상이면 됩니다(`git log --oneline` 이 보여 주는 짧은 해시도 됩니다)\n\n'
     '`git log --oneline A..B` 는 A 뒤로 B 까지 쌓인 커밋을, 끝에 `-- 경로...` 를 붙이면 그 경로를 바꾼 커밋만 보여 줍니다.',
     '먼저 마지막 sync 지점을 출력에서 찾고, 그 뒤의 커밋을 운영에 영향을 주는 폴더로만 좁혀 보세요.',
     "grep 'Sync Revision' /srv/live/app-get.txt\nrev=$(awk '/^Sync Revision:/ {print $3}' /srv/live/app-get.txt)\n"
     f"cd {R}\ngit log --oneline $rev..main            # sync 뒤에 쌓인 커밋 전부\n"
     "git log --oneline $rev..main -- envs/prod base > /root/pending.txt\ncat /root/pending.txt\n\n"
     "# GitOps 에서는 git log 가 곧 배포 대기열이다. sync 전에 '무엇이 나갈지' 를 이렇게 확인한다\n"
     "# base 처럼 여러 환경이 함께 쓰는 폴더의 변경은 staging 에서 확인하기 전에 prod 에도 반영될 수 있다. 공통 변경도 환경별로 나눠 올리는 팀이 많다",
     S1,
     [chk('적은 커밋 목록이 맞다', C1)])

# 2
b.nt('staging 에서 검수한 태그를 커밋으로 prod 에 올리기',
     f'{LAYOUT}\n\n`/srv/live/staging-qa.txt` 는 staging 검수 결과입니다. **검수를 통과한(`PASS`) 앱만** staging 에서 검수한 것과 같은 태그로 prod 에 올리려 합니다. '
     'GitOps 에서는 클러스터를 손으로 바꾸지 않고, 저장소의 `envs/prod/kustomization.yaml` 을 고쳐 커밋하는 것이 배포입니다.\n\n'
     '- 통과한 앱의 prod `newTag` 만 바꾼다(실패한 앱, staging 파일, 다른 줄은 그대로)\n' + COMMIT_RULES + '\n\n'
     '`newTag` 줄은 앱마다 있어서 `s/newTag: .*/.../` 를 그냥 쓰면 모든 앱이 바뀝니다. `sed -i "/shop\\/api$/{n;s/newTag: .*/newTag: 1.2.3/}" 파일` 처럼 '
     '`/패턴/{n;...}` 을 쓰면 패턴에 맞는 줄의 **다음 줄**에서만 바꿉니다.',
     '보고서의 태그가 staging overlay 의 태그와 같은지 먼저 보세요. 커밋 전에 `git diff` 로 바뀐 줄 수가 통과한 앱 수와 같은지 확인합니다.',
     f"cat /srv/live/staging-qa.txt\ncd {R}; cat envs/staging/kustomization.yaml envs/prod/kustomization.yaml\n"
     "for a in $(awk '$3 == \"PASS\" {print $1}' /srv/live/staging-qa.txt); do\n"
     "  t=$(awk -v a=$a '$1 == a && $3 == \"PASS\" {print $2}' /srv/live/staging-qa.txt)\n"
     "  sed -i \"/shop\\/$a$/{n;s/newTag: .*/newTag: $t/}\" envs/prod/kustomization.yaml\ndone\n"
     "git diff\ngit commit -am 'prod: staging 검수를 통과한 이미지로 올림'\ngit status --short\n\n"
     "# 같은 태그(같은 이미지)를 환경마다 올리는 것이 승격이다. prod 에서 이미지를 다시 빌드하지 않는다\n"
     "# 이 커밋이 main 에 들어가면 Argo CD 가 차이를 보고(OutOfSync) sync 할 때 prod 에 반영한다. 기록은 git log 에 남는다",
     S2,
     [chk('prod overlay 의 태그가 알맞다', C_EXP),
      chk('새 커밋으로 남겼고 바뀐 파일이 알맞다', COMMITTED)])

# 3
b.nt('문제 커밋만 git revert 로 되돌리기',
     f'{LAYOUT}\n\n`/srv/live/incident.txt` 를 읽어 보세요. 운영에 올린 커밋 하나 때문에 장애가 났습니다. 그 **커밋 하나만** 되돌리세요. 그 뒤에 들어간 다른 커밋의 변경은 남아야 합니다.\n\n'
     f'{COMMIT_RULES}. 이미 공유된 `main` 의 이력을 지우면(`reset`) 다른 사람의 저장소와 Argo CD 의 기록이 어긋납니다\n\n'
     '`git revert <커밋>` 은 그 커밋의 변경을 거꾸로 적용한 **새 커밋**을 만듭니다(`--no-edit` 를 붙이면 메시지 편집 없이 바로 커밋). '
     '특정 파일을 바꾼 커밋과 변경 내용은 `git log -p -- 경로` 로 봅니다.',
     '장애 기록에 나온 태그가 어느 커밋에서 들어갔는지 찾아보세요. 그 커밋 뒤에 같은 파일을 바꾼 다른 커밋이 있는지도 확인해 보세요.',
     f"cat /srv/live/incident.txt\ncd {R}\ngit log --oneline -- envs/prod      # prod 를 바꾼 커밋\n"
     "git log -p -- envs/prod/kustomization.yaml | head -40\n"
     "t=$(sed -n 's/.*새 태그: \\([^)]*\\)).*/\\1/p' /srv/live/incident.txt); echo $t\n"
     "c=$(git log --format=%h --grep=\"($t)\" -- envs/prod); git show $c      # 바뀐 줄이 그 태그인지 확인\n"
     "git revert --no-edit $c\ngit log --oneline -3; git status --short\n\n"
     "# revert 는 그 커밋의 변경만 거꾸로 적용하므로 뒤에 들어간 다른 앱의 변경은 남는다\n"
     "# 'git checkout <문제 커밋>^ -- 파일' 로 파일을 통째로 되돌리면 그 뒤 같은 파일에 들어간 다른 변경까지 지워진다",
     S3,
     [chk('문제 커밋의 변경만 빠지고 나머지는 남았다', C3),
      chk('이력을 고쳐 쓰지 않고 새 커밋으로 남겼다', C3_HIST)])

# 4
b.nt('Argo CD 앱이 보는 브랜치(리비전) 고치기',
     f'{LAYOUT}\n\n`main` 에 prod 이미지를 올리는 커밋을 여러 번 넣었는데 운영 앱 `shop-prod` 에 하나도 반영되지 않습니다. `/srv/live/app-get.txt` 는 `argocd app get shop-prod` 출력입니다. {NOTE}\n\n'
     'Argo CD 앱 정의(Application)도 이 저장소의 `argocd/` 에 있고, 상위 앱(app of apps)이 이 폴더를 클러스터에 맞춥니다. '
     '운영 앱은 **`main` 브랜치의 `envs/prod`** 를 봐야 합니다. `argocd/shop-prod.yaml` 에서 틀린 곳을 고쳐 커밋하세요.\n\n'
     '- 앱이 보는 브랜치는 `spec.source.targetRevision`, 폴더는 `spec.source.path` 입니다\n- 틀린 줄만 고친다(다른 줄과 다른 파일은 그대로)\n' + COMMIT_RULES,
     '출력의 `Target`·`Path` 를 저장소의 브랜치·태그 목록(`git branch`, `git tag`)과 폴더 구조, 그리고 잘 도는 `argocd/shop-staging.yaml` 과 비교해 보세요.',
     "grep -E '^(Target|Path|Sync Status):' /srv/live/app-get.txt\n"
     f"cd {R}; git branch; git tag; ls envs\ndiff argocd/shop-staging.yaml argocd/shop-prod.yaml\n"
     "sed -i 's|^    targetRevision: .*|    targetRevision: main|' argocd/shop-prod.yaml      # path 는 이미 envs/prod\n"
     "git diff\ngit commit -am 'shop-prod: main 브랜치를 보게 고침'\ngit status --short\n\n"
     "# Synced 는 '앱이 보는 브랜치·경로대로 맞춰졌다' 는 뜻일 뿐이다. 엉뚱한 곳을 보고 있어도 Synced·Healthy 로 보일 수 있다\n"
     "# 그래서 merge 했는데 반영이 안 되면 먼저 argocd app get 의 Target·Path 와 Sync Status 옆의 커밋 해시를 본다",
     S4,
     [chk('앱 정의가 main 의 envs/prod 를 본다', C_EXP),
      chk('새 커밋으로 남겼고 바뀐 파일이 알맞다', COMMITTED)])

b.choice('자동 sync 가 켜진 앱에서 이전 버전으로 돌아가기',
         'Argo CD 앱 `shop-staging` 은 자동 sync(`automated`)가 켜져 있습니다. 방금 올린 버전에 문제가 있어 이전 버전으로 돌아가려 합니다. 알맞은 방법은?',
         'Argo CD 의 History 화면에서 고르는 롤백이 자동 sync 와 어떻게 부딪힐지 생각해 보세요.',
         ['저장소에서 문제 커밋을 `git revert` 한 커밋을 main 에 넣는다',
          'Argo CD History 에서 이전 리비전을 골라 Rollback 을 누른다',
          '`kubectl set image` 로 클러스터의 이미지를 이전 태그로 바꾼다',
          '저장소 main 을 `git reset --hard` 로 되돌리고 강제로 push 한다'], 0,
         '기본 설정에서 Argo CD 는 자동 sync 가 켜진 앱의 롤백을 거부합니다("rollback cannot be initiated when auto-sync is enabled"). 롤백해도 다음 자동 sync 가 저장소 내용으로 다시 맞추기 때문입니다. '
         '`kubectl set image` 도 selfHeal 이 켜져 있으면 곧 저장소 상태로 되돌아갑니다. 강제 push 는 공유 이력을 지워 다른 사람의 저장소와 배포 기록을 어긋나게 합니다. '
         'GitOps 의 롤백은 문제 커밋을 revert 한 새 커밋이고, 그 기록이 git log 에 남습니다.')

b.fill('커밋 하나를 되돌리는 새 커밋',
       '운영 장애를 일으킨 커밋 `3f2a9c1` 만 되돌리는 새 커밋을, 메시지 편집 없이 바로 만들려 합니다. 빈칸을 고르세요.',
       '이력을 지우지 않고 "거꾸로 적용한 커밋" 을 더하는 명령입니다.',
       'git {0} --no-edit 3f2a9c1', ['revert', 'reset', 'restore', 'cherry-pick'], [0],
       '`git revert` 는 그 커밋의 변경을 거꾸로 적용한 새 커밋을 만들어 이력을 그대로 둡니다. `reset` 은 브랜치를 옛 커밋으로 옮겨 이력을 지우고(`--no-edit` 옵션도 없습니다), '
       '`restore` 는 작업 폴더의 파일만 되돌리며 커밋을 만들지 않습니다. `cherry-pick` 은 그 커밋의 변경을 한 번 더 적용합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 마지막으로 sync 한 커밋을 본다. 앞 7자리만 써도 된다
grep 'Sync Revision' /srv/live/app-get.txt

# 그 뒤에 쌓인 커밋 전부와, 그 가운데 prod 나 base 를 바꾼 커밋을 견줘 본다
cd /srv/gitops
git log --oneline b1621ee..main
git log --oneline b1621ee..main -- envs/prod base > /root/pending.txt
cat /root/pending.txt

# GitOps 에서는 git log 가 곧 배포 대기열이다. sync 전에 '무엇이 나갈지' 를 이렇게 확인한다
# base 처럼 여러 환경이 함께 쓰는 폴더의 변경은 staging 에서 확인하기 전에 prod 에도 반영될 수 있다. 공통 변경도 환경별로 나눠 올리는 팀이 많다''',
    2: EX + '''# RESULT 가 PASS 인 앱과 그 태그를 본다
cat /srv/live/staging-qa.txt

# 통과한 앱의 newTag 만 바꾼다
```edit /srv/gitops/envs/prod/kustomization.yaml
   - name: registry.example.com/shop/cart
-    newTag: 1.8.9
+    newTag: 1.8.11
```

cd /srv/gitops && git diff
cd /srv/gitops && git commit -am 'prod: staging 검수를 통과한 이미지로 올림' && git status --short

# 같은 태그(같은 이미지)를 환경마다 올리는 것이 승격이다. prod 에서 이미지를 다시 빌드하지 않는다
# 이 커밋이 main 에 들어가면 Argo CD 가 차이를 보고(OutOfSync) sync 할 때 prod 에 반영한다. 기록은 git log 에 남는다''',
    3: EX + '''# 문제의 앱과 새 태그(1.7.9)를 확인하고, prod 를 바꾼 커밋 가운데 그 태그로 올린 것을 찾는다
cat /srv/live/incident.txt
cd /srv/gitops
git log --oneline -- envs/prod

# 바뀐 줄이 맞는지 보고 그 커밋만 되돌린다
git show 471c324
git revert --no-edit 471c324
git log --oneline -n 3; git status --short

# revert 는 그 커밋의 변경만 거꾸로 적용하므로 뒤에 들어간 다른 앱의 변경은 남는다
# 'git checkout <문제 커밋>^ -- 파일' 로 파일을 통째로 되돌리면 그 뒤 같은 파일에 들어간 다른 변경까지 지워진다''',
    4: EX + '''# Target 이 앱이 보는 브랜치나 태그다. main 이어야 하는데 지금은 release-1.4 로 되어 있다
grep -E '^(Target|Path|Sync Status):' /srv/live/app-get.txt

```edit /srv/gitops/argocd/shop-prod.yaml
     repoURL: https://git.example.com/ops/shop-gitops.git
-    targetRevision: release-1.4
+    targetRevision: main
     path: envs/prod
```

cd /srv/gitops && git diff
cd /srv/gitops && git commit -am 'shop-prod: main 브랜치를 보게 고침' && git status --short

# Synced 는 '앱이 보는 브랜치·경로대로 맞춰졌다' 는 뜻일 뿐이다. 엉뚱한 곳을 보고 있어도 Synced·Healthy 로 보일 수 있다
# 그래서 merge 했는데 반영이 안 되면 먼저 argocd app get 의 Target·Path 와 Sync Status 옆의 커밋 해시를 본다'''
})

if __name__ == '__main__':
    preview(b)
