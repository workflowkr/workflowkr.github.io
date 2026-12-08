# WorkflowKR 웹 배포

이 저장소는 WorkflowKR 웹 시안을 GitHub Pages에 올리기 위한 배포용 저장소입니다. 초기 웹 파일은 기존 저장소의 `website_demo/`에서 가져왔습니다.

- `web.html`과 `assets/`는 확정본 **v3**입니다. [기본 웹](https://workflowkr.github.io/)
- `experiments/v4/web.html`과 `experiments/v4/assets/`는 뉴스 카드를 실험하는 **v4 시안**입니다. [v4 미리보기](https://workflowkr.github.io/experiments/v4/)
- `bash scripts/build-pages.sh`는 확정본만 임시 폴더에 만듭니다. 실험본도 함께 확인하려면 `--with-experiments`를 붙입니다.

## GitHub Pages 배포

1. 공개할 시안 내용을 확인하고 저장소를 공개로 전환합니다. [GitHub Pages 지원 범위](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
2. 저장소의 **Settings → Pages → Build and deployment → Source**에서 **GitHub Actions**를 선택합니다.
3. **Actions → Deploy WorkflowKR website → Run workflow**에서 기본 브랜치를 선택해 실행합니다. 배포가 끝나면 실행 결과에서 사이트 주소를 확인할 수 있습니다.

GitHub Pages 배포에서는 확정본을 기본 주소에, v4 시안을 `/experiments/v4/`에 올립니다. 회원가입과 행사 신청은 시연용 화면입니다.

## 바이오인포매틱스 새 소식

**Collect Bioinformatics News** 작업이 매일 오전 5시 17분(한국 시간)에 NCBI Insights, Nextflow·nf-core 릴리스, Europe PMC에서 제목·날짜·원문 주소를 수집하도록 예약되어 있습니다. Europe PMC에 응답 문제가 있으면 PubMed에서 논문 후보를 가져옵니다. 실행 결과는 `bio-news-candidates`(후보 JSON)에 저장됩니다. **Actions**에서 직접 실행할 수도 있습니다.

저장소의 **Settings → Secrets and variables → Actions**에 `NEWS_IMAGE_API_KEY`로 이미지 생성이 가능한 OpenAI API 키를 등록하면, 같은 실행에서 데이터·도구·논문 분류별 최신 후보 최대 한 건의 AI 일러스트를 생성합니다. 이미 만든 표지는 캐시가 남아 있을 때 재사용합니다. 검토용 WebP 표지와 원문 목록은 실행 결과의 `bio-news-covers`에서 확인할 수 있습니다. 키가 비어 있으면 후보 수집까지 진행합니다. 홈 카드 반영은 별도 편집과 배포를 거칩니다.

뉴스 워크플로는 분류별로 현재 카드보다 새 후보가 있으면 `experiments/v4/web.html`과 검토용 표지 파일의 변경을 준비합니다. 기사 제목은 원문을 사용하며, 개별 표지를 생성하지 못한 경우 분류별 기본 표지를 표시합니다. `v4-news-proposal` 결과 파일에서 변경 내용을 확인할 수 있습니다.

같은 저장소의 **Settings → Secrets and variables → Actions**에 `NEWS_PR_TOKEN`을 등록하면 열려 있는 자동 뉴스 PR이 없을 때 검토용 PR을 엽니다. 토큰은 `workflowkr/workflowkr.github.io`에 한정한 fine-grained 토큰을 사용하며 **Contents: Read and write**, **Pull requests: Read and write** 권한이 필요합니다. 운영진이 원문, 문구, 이미지와 링크를 확인하고 병합하면 `experiments/v4/web.html` 또는 `experiments/v4/assets/`의 변경이 GitHub Pages 배포를 시작합니다. [GitHub 토큰 설정 안내](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)

## AWS S3 및 CloudFront 배포

**현재 승인된 AWS 배포본은 `v3`입니다.** 뉴스 카드를 추가하기 전의 커밋 `930e116`에 `v3` 태그를 지정했습니다. Actions는 `main`에서 실행하며 S3에 올리는 웹 파일은 `refs/tags/v3`에서 가져옵니다.

AWS에서 준비한 사이트용 S3 버킷과 CloudFront 배포를 사용합니다. CloudFront의 기본 루트 객체는 `index.html`로 설정합니다. GitHub 저장소에서 **Settings → Secrets and variables → Actions → Variables**로 가서 다음 값을 등록합니다.

| 변수 | 값 |
| --- | --- |
| `AWS_DEPLOY_ROLE_ARN` | 이 저장소의 GitHub Actions가 맡을 AWS IAM 역할 ARN |
| `AWS_SITE_BUCKET` | 웹 파일을 올릴 S3 버킷 이름 |
| `AWS_CLOUDFRONT_DISTRIBUTION_ID` | 웹 사이트용 CloudFront 배포 ID |
| `AWS_REGION` | S3 버킷 리전. 생략하면 `ap-northeast-2` |

AWS IAM에서 GitHub OIDC의 대상(`aud`)을 `sts.amazonaws.com`으로 설정하고, 이 저장소의 `aws-production` 배포 환경에 해당하는 주체(`sub`)만 허용합니다.

```text
repo:workflowkr@358994628/workflowkr.github.io@1464971765:environment:aws-production
```

IAM 역할에는 사이트 버킷 목록 조회, `index.html` 및 `assets/` 업로드, 지정 CloudFront 배포의 캐시 무효화 권한을 부여합니다. [GitHub Actions AWS OIDC 안내](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)

**Actions → Deploy WorkflowKR website to AWS → Run workflow**에서 `main`으로 실행합니다. 실행을 시작하면 `aws-production` 승인자가 검토합니다. 기본값인 `check_only`는 승인 후 역할 인증과 S3 접근을 확인합니다. 실제 배포할 때는 `check_only` 선택을 해제합니다.
