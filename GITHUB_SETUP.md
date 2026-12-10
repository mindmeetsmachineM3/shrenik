# GitHub setup (Marathi)

## 1. Repo
Tumcha jo Biz repo aahe tyaat jhaadun sagle jooney files kadhaa (kit/ folder, autopost.py, make.py, config.json, post.yml, README ...), kinva nava repo banva
(nava repo suchavto: tyat jooney Biz che goshti nasatat). Ha zip madhla SAGLA content repo chya root madhye upload kara:
post.py due.py story.py reel.py noir.py gfx.py sound.py voice.py ig.py ff.py make.py requirements.txt .gitignore README.md fonts/ .github/workflows/post.yml
Dhyan dya: `.github/workflows/post.yml` hi file barobar tya foldermadhye pahije. Jooni post.yml / pack.yml aslyas delete kara.

## 2. Secrets (Settings > Secrets and variables > Actions > New repository secret)
IG_USER_ID, IG_ACCESS_TOKEN, CLOUDINARY_CLOUD_NAME, CLOUDINARY_UPLOAD_PRESET, GEMINI_API_KEY
(Instagram page cha token/ID tech vapra jya page var pan post karaycha aahe.)

## 3. Test (Actions > "Thriller auto-post" > Run workflow)
a) `diagnose` tick -> Account / quota / Cloudinary / Gemini key sagle "OK" dishayla hava.
b) `dry_run` tick theva, force = 1 -> Part 1 banto, post hot nahi. Run zhalyavar "output" artifact madhun mp4 ghevun baghaa, aaivaj aika.
c) sagle theek asel tar `dry_run` kaadha, force = 1 -> pahila Reel post hoto. Mag force = 2, 3 (kinva ratri paryant automatic).

## 4. Rojche
Job dar 20 minitani check karto (free, 10 sekand). Nava divas suru zhala ki goshta shodhto, mag 3 vel random post karto:
Part 1 dupari 11:30-2:00, Part 2 sandhyakali 4:30-7:00, Part 3 ratri 8:30-10:30. Ek Reel banvayla 4-6 minite lagtat.
Private repo madhye GitHub Actions che minutes limited astat (mahinyala 2000). Roz sudhaarana 20 minute vaparle jatat, tyaamule paise sampat naslyas theek.

## 5. Kahi chukle tar
Actions madhye run ughdaa. "TOKEN PROBLEM" = IG_ACCESS_TOKEN navin kara. "Cloudinary upload failed" = preset/cloud name tapasaa.
"voice: edge:..." disle tar Gemini aaivaj chalala nahi (Edge vaparla); GEMINI_API_KEY ani quota tapasaa.

## 6. GitHub cha schedule chaalat nahi tar (khara upay: cron-job.org)

GitHub che "schedule" kadhi kadhi divas bhar chaalat nahi. Tyaasaathi free sevaa cron-job.org dar 20 minitani GitHub la bolavte.

GitHub > tumcha photo > Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token. Repository access: only select repositories > hach repo. Permissions: Repository permissions > Actions = Read and write. Token copy kara (tashich paahila milato). Konalaa dyaayachaa nahi, repo madhye taakaaychaa nahi.
cron-job.org var free account > Create cronjob: URL: https://api.github.com/repos/<tumcha-user>/<repo-nav>/actions/workflows/post.yml/dispatches Schedule: Every 20 minutes, 10:30 te 23:50 (Timezone: Asia/Kolkata) Advanced > Request method: POST Headers: Authorization: Bearer <TOKEN> Accept: application/vnd.github+json X-GitHub-Api-Version: 2022-11-28 Content-Type: application/json Request body: {"ref":"main","inputs":{"dry_run":"false"}}
cron-job.org madhye "Test run" daba. Response 204 = chhan. Actions madhye navin run "Manually run" disel (tya 10 sekandaat sampto jar kaahi due nasel). "dry_run":"false" dene garjeche aahe, nahi tar fakta video banto, post hot nahi.
