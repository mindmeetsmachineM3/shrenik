# GitHub setup (Marathi)

## 1. Files
Hya zip madhla SAGLA content repo chya root madhye upload kara (jooni files overwrite hotil). state.json DELETE karu nakaa: tyaat aaj chi goshta ani partachi sthiti aahe (jooni format aapoaap navya format madhye badalte).
Important: `.github/workflows/post.yml` ani `manual.yml` tya foldermadhye pahijet. Jooni slots/due files aslyas overwrite hotil.

## 2. Secrets (Settings > Secrets and variables > Actions)
IG_USER_ID, IG_ACCESS_TOKEN, CLOUDINARY_CLOUD_NAME, CLOUDINARY_UPLOAD_PRESET, GEMINI_API_KEY (te tech aahet).

## 3. Kaay hoil (nava niyam)
- Roj 4 Reels. Ek goshta = 6-10 Parts; udyaachi uddyaa pudhe chaalto, goshta sampli ki nava story lagech suru.
- Pratyek Reel chya shevti aavaaz ani motha FOLLOW card: "Agla part aur bhi interesting hai. Abhi follow karo, taaki miss na ho."
- Vel (IST): 10-11:30, 13:30-15, 17:30-19, 20:30-22:30, random.

## 4. Test
Actions > "Thriller MANUAL post" > Run workflow: count = 1, dry_run tick = fakt video banto, post hot nahi. Tick kaadhla ki post hoto (count 2/3/4 = ek veli kahi Reels, goshti chya kramaane).

## 5. Schedule chaalat nasel tar (GitHub chi marma)
Aata ek run ne sagle rahilele slots post hotaat (catch-up), mhanje divasaatun ekda jari run aala tari 4 Reels jaatat. Tarihi nit-nitya velevar hav asel tar:

## 6. cron-job.org (free) - dar 10-20 minitani GitHub la bolavto
1. GitHub > tumcha photo > Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token. Repository access: only select repositories > hach repo. Repository permissions > **Actions = Read and write**. Token copy kara (konalaa dyaayachaa nahi).
2. cron-job.org var free account > Create cronjob:
   URL:      https://api.github.com/repos/<tumcha-user>/<repo-nav>/actions/workflows/post.yml/dispatches
   Schedule: Every 15 minutes, 10:00 te 23:30 (Timezone: Asia/Kolkata)
   Request method: POST
   Headers:  Authorization: Bearer <TOKEN>
             Accept: application/vnd.github+json
             X-GitHub-Api-Version: 2022-11-28
             Content-Type: application/json
   Request body: {"ref":"main","inputs":{"dry_run":"false"}}
3. "Test run": response 204 = chhan. Actions madhye "Manually run" disel (jar kahi due nasel tar 10 sekandaat sampto).
`"dry_run":"false"` dene garjeche aahe.

## 7. Kahi chukle tar
Actions madhye run ughdaa. "TOKEN PROBLEM" = IG_ACCESS_TOKEN navin kara. "FAILED:" = tya ओळीत karan; state.json badalat nahi, pudhchya run la parat prayatna hoto.
"Gemini ... 429" = Gemini chi free limit; aapoaap pudhche prayatna/ tayaar goshti vaprali jaate.
