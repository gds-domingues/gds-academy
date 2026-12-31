// Gerado por packages/client/generate.py. Edite o contrato de origem.
export type Activity = { title: string; minutes: number; reason: string };
export type AnswerRequest = { active_seconds?: number; selected: string | null; revision: number; confidence?: number | null; flagged?: boolean };
export type Attempt = { id: string; status: string; items: Array<AttemptItem>; repeated: number; limited_pool: boolean };
export type AttemptItem = { selected: string | null; revision: number; confidence?: number | null; flagged?: boolean; slot: number; stem: string; options: Array<Option> };
export type BookRef = { id: string; slug: string; title: string; origin: OriginEnum };
export type Calendar = { days: Array<StudyDay>; overflow_minutes: number };
export type Career = { result: Record<string, unknown> };
export type CareerCommandActionEnum = "preview" | "issue" | "revoke";
export type CareerCommandRequest = { action: CareerCommandActionEnum; edition?: string; lab?: string; id?: string; name?: string; preview?: string; consent?: boolean };
export type ChapterDetail = { id: string; position: number; title: string; summary: string; locked: boolean; accessible: boolean; objectives: Array<Objective>; edition_id: string; book: BookRef; origin: OriginEnum };
export type ChapterSummary = { id: string; position: number; title: string; summary: string; locked: boolean; accessible: boolean; objectives: Array<Objective> };
export type Community = { result: Record<string, unknown> };
export type CommunityCommandActionEnum = "view" | "join" | "leave" | "rank" | "unrank" | "play" | "mute" | "unmute" | "report" | "dismiss" | "suspend" | "reinstate";
export type CommunityCommandRequest = { action: CommunityCommandActionEnum; edition: string; room: string; season: string; consent?: boolean; target?: string; reason?: ReasonEnum; stage?: number; choice?: number };
export type Course = { id: string; slug: string; title: string; description: string; origin: OriginEnum; editions: Array<Edition> };
export type CsrfResponse = { csrf_token: string };
export type Dashboard = { origin: string; xp: number; level: number; rank: string; remaining: number; attempts: number; passed: number; recent: Array<History>; chapters: Array<Evidence> };
export type Edition = { id: string; book: BookRef; version: number; language: string; title: string; origin: OriginEnum; enrolled: boolean };
export type Enrollment = { id: string; active: boolean; created_at: string; edition: Edition };
export type EnrollmentCreateRequest = { edition: string };
export type Error = { code: string; message: string; fields: Record<string, Array<string>>; request_id: string };
export type Evidence = { edition: string; chapter: string; title: string; sample: number; mean: number | null; precision: number | null; perfect: number; state: string; confidence: Record<string, number>; blind_spots: number; trend: number | null; from_date: string | null; to_date: string | null };
export type GradedItem = { slot: number; stem: string; selected: string | null; credit: number; explanation: string; source: Reference; options: Array<GradedOption> };
export type GradedOption = { id: string; text: string; credit: number; rationale: string };
export type History = { id: string; edition: string; chapter: string; title: string; finished_at: string; earned: number; possible: number; perfect: number; passed: boolean };
export type Image = { id: string; position: number; section_anchor: string | null; alt_text: string; caption: string; page_index: number | null };
export type Intelligence = { result: Record<string, unknown> };
export type Lab = { result: Record<string, unknown> };
export type LabCommandActionEnum = "start" | "choose" | "finish" | "open";
export type LabCommandRequest = { action: LabCommandActionEnum; edition?: string; scenario?: ScenarioEnum; variant?: VariantEnum; id?: string; step?: number; choice?: number; revision?: number };
export type Lesson = { id: string; title: string; summary: string; estimated_minutes: number; position: number; reading: Position; chapter_id: string; sections: Array<Section>; images: Array<Image> };
export type LessonSummary = { id: string; title: string; summary: string; estimated_minutes: number; position: number; reading: Position };
export type Live = { status: string; service: string };
export type LoginRequestRequest = { username: string; password: string };
export type Me = { id: string; username: string; display_name: string; email: unknown; language: string; timezone: string; roles: Array<string>; organization: OrganizationScope };
export type Memory = { today: string; zone: string; minutes: number; rest: Array<number>; target: string; focus: boolean; cards: Array<MemoryCard>; skills: Array<SkillProfile>; suggestions: Array<Suggestion>; pauses: Record<string, string | null>; due: number; done: number; retention: number | null; coverage: number | null; calendar: Calendar };
export type MemoryCard = { id: string; chapter: string; objective: string; objective_title: string; version: number; stem: string; credit: number; confidence: number | null; source: string; page: string | null; selected: string | null; rationale: string; ideal: string; why: string; explanation: string; options: Array<RecallOption>; blind: boolean; uncertain: boolean; misses: number; cause: string; revision: number; due: string; history: Array<RecallEntry> };
export type MemoryCommandActionEnum = "configure" | "ignore" | "postpone" | "resume" | "note" | "review";
export type MemoryCommandRequest = { action: MemoryCommandActionEnum; zone?: string; minutes?: number; target?: string; rest?: Array<number>; focus?: boolean; source?: string; resume?: string; card?: string; cause?: string; revision?: number; rating?: RatingEnum; selected?: string };
export type Note = { lesson: string; position: number; text: string; id: string; created_at: string };
export type NoteCreateRequest = { lesson: string; position: number; text: string };
export type Notes = { count: number; next: string | null; previous: string | null; results: Array<Note> };
export type Objective = { id: string; code: string; title: string; description: string };
export type Option = { id: string; text: string };
export type OrganizationScope = { id: string; name: string; slug: string; is_demo: boolean };
export type Organizations = { result: Record<string, unknown> };
export type OrganizationsCommandActionEnum = "switch" | "accept" | "create" | "group" | "invite" | "cancel" | "remove" | "assign" | "withdraw" | "enroll";
export type OrganizationsCommandRequest = { action: OrganizationsCommandActionEnum; current: string; target?: string; group?: string; edition?: string; due?: string; name?: string; token?: string };
export type OriginEnum = "production" | "demo";
export type PaginatedChapters = { count: number; next: string | null; previous: string | null; results: Array<ChapterSummary> };
export type PaginatedCourses = { count: number; next: string | null; previous: string | null; results: Array<Course> };
export type PaginatedHistory = { count: number; next: string | null; previous: string | null; results: Array<History> };
export type PaginatedRecommendation = { count: number; next: string | null; previous: string | null; results: Array<Recommendation> };
export type PaginatedSkill = { count: number; next: string | null; previous: string | null; results: Array<Skill> };
export type PaginatedXPEntry = { count: number; next: string | null; previous: string | null; results: Array<XPEntry> };
export type Position = { position: number; completed: boolean; revision: number };
export type PositionRequest = { position: number; completed: boolean; revision: number };
export type PracticeCommandActionEnum = "start" | "open" | "answer" | "abandon";
export type PracticeCommandModeEnum = "blitz" | "precision" | "survival" | "diagnostic" | "random" | "investigation" | "career" | "puzzle" | "daily" | "redemption";
export type PracticeCommandRequest = { action: PracticeCommandActionEnum; edition?: string; mode?: PracticeCommandModeEnum; size?: number; session?: string; position?: number; selected?: string };
export type ProfileEnum = "teacher" | "mentor" | "examiner" | "interviewer" | "socratic" | "specialist";
export type RatingEnum = "again" | "hard" | "unsure" | "sure";
export type Ready = { status: string; checks: Record<string, string> };
export type ReasonEnum = "abuse" | "spam" | "conduct";
export type RecallEntry = { day: string; credit: number; rating: string; due: string };
export type RecallOption = { id: string; text: string };
export type Recommendation = { edition: string; chapter: string; title: string; sample: number; mean: number | null; precision: number | null; perfect: number; state: string; confidence: Record<string, number>; blind_spots: number; trend: number | null; from_date: string | null; to_date: string | null; objective: string; code: string; reason: string; action: string };
export type Reference = { lesson: string | null; anchor: string | null; section: string; page: string; page_index: number | null };
export type Result = { id: string; earned: number; possible: number; percent: number; perfect_count: number; passed: boolean; completed: boolean; next_chapter: string | null; items: Array<GradedItem>; next_action: string };
export type ScenarioEnum = "login" | "message" | "access" | "recovery" | "vendor";
export type Section = { id: string; position: number; anchor: string; title: string; body: string };
export type SessionInfo = { demo: boolean; guest: boolean; signed_in: boolean };
export type Simulation = { result: Record<string, unknown> };
export type SimulationCommandActionEnum = "start" | "open" | "save" | "finish";
export type SimulationCommandRequest = { action: SimulationCommandActionEnum; edition?: string; id?: string; blueprint?: string; revision?: number; position?: number; choices?: Array<string>; flagged?: boolean };
export type Skill = { edition: string; chapter: string; title: string; sample: number; mean: number | null; precision: number | null; perfect: number; state: string; confidence: Record<string, number>; blind_spots: number; trend: number | null; from_date: string | null; to_date: string | null; objective: string; code: string };
export type SkillProfile = { edition: string; chapter: string; title: string; sample: number; mean: number | null; precision: number | null; perfect: number; state: string; confidence: Record<string, number>; blind_spots: number; trend: number | null; from_date: string | null; to_date: string | null; objective: string; code: string; studied: boolean; overdue: number };
export type StudioCommandRequest = { collection: string; action: string; payload?: Record<string, unknown> };
export type StudioResponse = { result: Record<string, unknown> };
export type Study = { lessons: Array<LessonSummary>; active: string | null; latest: string | null; resume: string | null; passed: boolean };
export type StudyDay = { date: string; activities: Array<Activity>; reserve_minutes: number };
export type SubmitRequest = { confirm_blank?: boolean };
export type Suggestion = { title: string; minutes: number; reason: string; source: string; chapter: string; priority: number; date: string };
export type Training = { result: Record<string, unknown> };
export type Tutor = { result: Record<string, unknown> };
export type TutorCommandActionEnum = "ask" | "cancel" | "contest" | "forget";
export type TutorCommandModeEnum = "search" | "compare" | "analogy" | "simple" | "review" | "map" | "faq" | "week" | "feynman" | "teach";
export type TutorCommandRequest = { action: TutorCommandActionEnum; edition?: string; id?: string; request_id?: string; query?: string; explanation?: string; mode?: TutorCommandModeEnum; profile?: ProfileEnum; consent?: boolean };
export type VariantEnum = "confirm" | "deny";
export type VerificationRequest = { code: string };
export type XPEntry = { rule: string; delta: number; version: number; created_at: string; result_id: string | null };

export class ApiError extends globalThis.Error {
  constructor(public status:number,public code:string,message:string){super(message)}
}
async function send<T>(method:string,path:string,body?:unknown,key?:string):Promise<T>{
  const headers:Record<string,string>={Accept:"application/json"};
  if(method!=="GET"){
    headers["X-CSRFToken"]=(await send<CsrfResponse>("GET","/api/v1/auth/csrf")).csrf_token;
    headers["Content-Type"]="application/json";
  }
  if(key) headers["Idempotency-Key"]=key;
  const res=await fetch(path,{method,credentials:"same-origin",cache:"no-store",headers,body:JSON.stringify(body)});
  if(res.status===204)return undefined as T;
  const data=await res.json().catch(()=>null);
  if(!res.ok||!data) throw new ApiError(res.status,data?.code??"network",data?.message??"Serviço indisponível. Tente novamente.");
  return data as T;
}
function suffix(query:Record<string,string|number|undefined>){
  const params=new URLSearchParams();
  for(const [key,value] of Object.entries(query)) if(value!==undefined) params.set(key,String(value));
  return params.size?"?"+params.toString():"";
}
export const api = {
  attempts_retrieve: (id: string) => send<Attempt>("GET", `/api/v1/attempts/${encodeURIComponent(id)}`),
  attempts_save_answer: (id: string, slot: number, data: AnswerRequest) => send<AttemptItem>("PUT", `/api/v1/attempts/${encodeURIComponent(id)}/answers/${encodeURIComponent(slot)}`,data),
  attempts_result: (id: string) => send<Result>("GET", `/api/v1/attempts/${encodeURIComponent(id)}/result`),
  attempts_retry: (id: string) => send<Attempt>("POST", `/api/v1/attempts/${encodeURIComponent(id)}/retry`),
  attempts_submit: (id: string, data: SubmitRequest, key:string) => send<Result>("POST", `/api/v1/attempts/${encodeURIComponent(id)}/submit`,data,key),
  auth_csrf: () => send<CsrfResponse>("GET", `/api/v1/auth/csrf`),
  auth_login: (data: LoginRequestRequest) => send<Me>("POST", `/api/v1/auth/login`,data),
  auth_logout: () => send<void>("POST", `/api/v1/auth/logout`),
  chapters_retrieve: (id: string) => send<ChapterDetail>("GET", `/api/v1/chapters/${encodeURIComponent(id)}`),
  attempts_start: (id: string) => send<Attempt>("POST", `/api/v1/chapters/${encodeURIComponent(id)}/attempts`),
  chapter_study: (id: string) => send<Study>("GET", `/api/v1/chapters/${encodeURIComponent(id)}/study`),
  courses_list: (query: { page?: number; page_size?: number } = {}) => send<PaginatedCourses>("GET", `/api/v1/courses${suffix(query)}`),
  demo_enter: () => send<Me>("POST", `/api/v1/demo/enter`),
  demo_reset: () => send<void>("POST", `/api/v1/demo/reset`),
  edition_chapters_list: (id: string, query: { page?: number; page_size?: number } = {}) => send<PaginatedChapters>("GET", `/api/v1/editions/${encodeURIComponent(id)}/chapters${suffix(query)}`),
  enrollments_create: (data: EnrollmentCreateRequest) => send<Enrollment>("POST", `/api/v1/enrollments`,data),
  health_live_retrieve: () => send<Live>("GET", `/api/v1/health/live`),
  health_ready_retrieve: () => send<Ready>("GET", `/api/v1/health/ready`),
  lesson_illustration: (id: string) => `/api/v1/illustrations/${encodeURIComponent(id)}`,
  lessons_retrieve: (id: string) => send<Lesson>("GET", `/api/v1/lessons/${encodeURIComponent(id)}`),
  me_retrieve: () => send<Me>("GET", `/api/v1/me`),
  career_home: () => send<Career>("GET", `/api/v1/me/career`),
  career_command: (data: CareerCommandRequest) => send<Career>("POST", `/api/v1/me/career`,data),
  community_home: () => send<Community>("GET", `/api/v1/me/community`),
  community_command: (data: CommunityCommandRequest) => send<Community>("POST", `/api/v1/me/community`,data),
  me_dashboard: (query: { edition?: string } = {}) => send<Dashboard>("GET", `/api/v1/me/dashboard${suffix(query)}`),
  exams_home: () => send<Simulation>("GET", `/api/v1/me/exams`),
  exams_execute: (data: SimulationCommandRequest) => send<Simulation>("POST", `/api/v1/me/exams`,data),
  intelligence: (query: { edition?: string; objective?: string; period?: "day" | "week" | "month" | "year" } = {}) => send<Intelligence>("GET", `/api/v1/me/intelligence${suffix(query)}`),
  labs_home: () => send<Lab>("GET", `/api/v1/me/labs`),
  labs_command: (data: LabCommandRequest) => send<Lab>("POST", `/api/v1/me/labs`,data),
  memory_overview: () => send<Memory>("GET", `/api/v1/me/memory`),
  memory_update: (data: MemoryCommandRequest) => send<Memory>("POST", `/api/v1/me/memory`,data),
  organizations_home: () => send<Organizations>("GET", `/api/v1/me/organizations`),
  organizations_command: (data: OrganizationsCommandRequest) => send<Organizations>("POST", `/api/v1/me/organizations`,data),
  practice_summary: () => send<Training>("GET", `/api/v1/me/practice`),
  practice_play: (data: PracticeCommandRequest) => send<Training>("POST", `/api/v1/me/practice`,data),
  me_recommendations: (query: { edition?: string; page?: number; page_size?: number } = {}) => send<PaginatedRecommendation>("GET", `/api/v1/me/recommendations${suffix(query)}`),
  me_reviews: (query: { edition?: string; page?: number; page_size?: number } = {}) => send<PaginatedHistory>("GET", `/api/v1/me/reviews${suffix(query)}`),
  me_skills: (query: { edition?: string; page?: number; page_size?: number } = {}) => send<PaginatedSkill>("GET", `/api/v1/me/skills${suffix(query)}`),
  tutor_home: () => send<Tutor>("GET", `/api/v1/me/tutor`),
  tutor_command: (data: TutorCommandRequest) => send<Tutor>("POST", `/api/v1/me/tutor`,data),
  me_xp: (query: { edition?: string; page?: number; page_size?: number } = {}) => send<PaginatedXPEntry>("GET", `/api/v1/me/xp${suffix(query)}`),
  notes_list: (query: { lesson: string; page?: number; page_size?: number }) => send<Notes>("GET", `/api/v1/notes${suffix(query)}`),
  notes_create: (data: NoteCreateRequest) => send<Note>("POST", `/api/v1/notes`,data),
  reading_save: (id: string, data: PositionRequest) => send<Position>("PUT", `/api/v1/progress/${encodeURIComponent(id)}`,data),
  session_info: () => send<SessionInfo>("GET", `/api/v1/session`),
  studio_list: () => send<StudioResponse>("GET", `/api/v1/studio`),
  studio_command: (data: StudioCommandRequest) => send<StudioResponse>("POST", `/api/v1/studio`,data),
  verify_grant: (data: VerificationRequest) => send<Career>("POST", `/api/v1/verify`,data),
};
