-- 참고 문서 깨진 링크 고침 (2026-12-01 전체 링크 점검: 889개 중 404 가 4개).
-- man7.org 에 없는 dig·iperf3·zip 은 Debian 매뉴얼로, git-scm 한국어판은 바뀐 주소로 바꾼다. 같은 SQL 을 다시 실행해도 결과가 같다.
UPDATE quest SET docs = REPLACE(docs, 'https://man7.org/linux/man-pages/man1/dig.1.html', 'https://manpages.debian.org/bookworm/bind9-dnsutils/dig.1.en.html')
WHERE docs LIKE '%https://man7.org/linux/man-pages/man1/dig.1.html%';
UPDATE quest SET docs = REPLACE(docs, 'https://man7.org/linux/man-pages/man1/iperf3.1.html', 'https://manpages.debian.org/bookworm/iperf3/iperf3.1.en.html')
WHERE docs LIKE '%https://man7.org/linux/man-pages/man1/iperf3.1.html%';
UPDATE quest SET docs = REPLACE(docs, 'https://man7.org/linux/man-pages/man1/zip.1.html', 'https://manpages.debian.org/bookworm/zip/zip.1.en.html')
WHERE docs LIKE '%https://man7.org/linux/man-pages/man1/zip.1.html%';
UPDATE quest SET docs = REPLACE(docs, 'https://git-scm.com/book/ko/v2/GitHub-%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8%EC%97%90-%EA%B8%B0%EC%97%AC%ED%95%98%EA%B8%B0', 'https://git-scm.com/book/ko/v2/GitHub-GitHub-%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8%EC%97%90-%EA%B8%B0%EC%97%AC%ED%95%98%EA%B8%B0')
WHERE docs LIKE '%https://git-scm.com/book/ko/v2/GitHub-\%ED\%94\%84\%EB\%A1\%9C\%EC\%A0\%9D\%ED\%8A\%B8\%EC\%97\%90-\%EA\%B8\%B0\%EC\%97\%AC\%ED\%95\%98\%EA\%B8\%B0%';
