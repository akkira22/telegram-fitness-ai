--
-- PostgreSQL database dump
--

\restrict AA1NZongTNL6EvtWc4sGwHyXWs7MTubtcLH6QLWDKaPLUWMXqKQDboV9sckzmUn

-- Dumped from database version 15.20
-- Dumped by pg_dump version 15.20

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: ai_interactions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_interactions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    ai_job_id uuid,
    ai_mode character varying(50) NOT NULL,
    prompt_version character varying(50) NOT NULL,
    input_metadata_json jsonb,
    output_metadata_json jsonb,
    model_route character varying(100),
    latency_ms integer NOT NULL,
    tokens_used integer,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_interactions_mode CHECK (((ai_mode)::text = ANY ((ARRAY['food_vision'::character varying, 'text_parser'::character varying, 'coach'::character varying, 'analyst'::character varying, 'other'::character varying])::text[])))
);


--
-- Name: ai_jobs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ai_jobs (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    idempotency_key character varying(256) NOT NULL,
    user_id uuid NOT NULL,
    task_type character varying(50) NOT NULL,
    status character varying(50) DEFAULT 'pending'::character varying NOT NULL,
    model_id character varying(100),
    model_route character varying(100),
    attempts integer DEFAULT 0 NOT NULL,
    input_hash character varying(64),
    output_hash character varying(64),
    error_code character varying(50),
    error_message text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    started_at timestamp with time zone,
    completed_at timestamp with time zone,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_jobs_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'processing'::character varying, 'completed'::character varying, 'failed'::character varying, 'retryable'::character varying])::text[]))),
    CONSTRAINT check_jobs_task_type CHECK (((task_type)::text = ANY ((ARRAY['food_vision'::character varying, 'food_text_parser'::character varying, 'label_ocr'::character varying, 'nutrition_coach'::character varying, 'progress_analyst'::character varying, 'body_scan_analyst'::character varying])::text[])))
);


--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: audit_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.audit_events (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    actor_id uuid,
    action character varying(100) NOT NULL,
    entity_type character varying(100) NOT NULL,
    entity_id uuid,
    metadata_json jsonb,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: body_measurements; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.body_measurements (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    measured_at timestamp with time zone NOT NULL,
    waist_cm numeric(5,2),
    neck_cm numeric(5,2),
    hips_cm numeric(5,2),
    chest_cm numeric(5,2),
    thigh_cm numeric(5,2),
    arm_cm numeric(5,2),
    notes text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_deleted boolean DEFAULT false NOT NULL
);


--
-- Name: body_scans; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.body_scans (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    mode character varying(50) DEFAULT 'quick'::character varying NOT NULL,
    front_photo_id uuid,
    side_photo_id uuid,
    back_photo_id uuid,
    result_json jsonb,
    model_id character varying(100),
    model_version character varying(50),
    prompt_version character varying(50),
    confidence character varying(20),
    status character varying(50) DEFAULT 'pending'::character varying NOT NULL,
    error_message text,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_deleted boolean DEFAULT false NOT NULL,
    CONSTRAINT check_scans_confidence CHECK ((((confidence)::text = ANY ((ARRAY['low'::character varying, 'medium'::character varying, 'high'::character varying])::text[])) OR (confidence IS NULL))),
    CONSTRAINT check_scans_mode CHECK (((mode)::text = ANY ((ARRAY['quick'::character varying, 'extended'::character varying])::text[]))),
    CONSTRAINT check_scans_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'processing'::character varying, 'completed'::character varying, 'failed'::character varying])::text[])))
);


--
-- Name: consents; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.consents (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    consent_type character varying(50) NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    granted_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    revoked_at timestamp with time zone,
    provider_disclosure text,
    metadata_json jsonb,
    CONSTRAINT check_consents_type CHECK (((consent_type)::text = ANY ((ARRAY['terms'::character varying, 'data_processing'::character varying, 'external_ai_processing'::character varying, 'marketing'::character varying])::text[])))
);


--
-- Name: exercises; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.exercises (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    name character varying(256) NOT NULL,
    category character varying(100) NOT NULL,
    description text,
    target_muscles jsonb,
    difficulty character varying(50) DEFAULT 'intermediate'::character varying NOT NULL,
    equipment jsonb,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_exercises_category CHECK (((category)::text = ANY ((ARRAY['strength'::character varying, 'cardio'::character varying, 'flexibility'::character varying, 'sports'::character varying, 'recovery'::character varying])::text[]))),
    CONSTRAINT check_exercises_difficulty CHECK (((difficulty)::text = ANY ((ARRAY['beginner'::character varying, 'intermediate'::character varying, 'advanced'::character varying])::text[])))
);


--
-- Name: food_entries; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.food_entries (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    eaten_at timestamp with time zone NOT NULL,
    meal_type character varying(50) NOT NULL,
    source_type character varying(50) DEFAULT 'manual'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    deleted_at timestamp with time zone,
    is_deleted boolean DEFAULT false NOT NULL,
    CONSTRAINT check_entries_meal_type CHECK (((meal_type)::text = ANY ((ARRAY['breakfast'::character varying, 'brunch'::character varying, 'lunch'::character varying, 'dinner'::character varying, 'snack'::character varying, 'other'::character varying])::text[]))),
    CONSTRAINT check_entries_source_type CHECK (((source_type)::text = ANY ((ARRAY['manual'::character varying, 'food_vision'::character varying, 'text_parser'::character varying, 'voice_parser'::character varying])::text[])))
);


--
-- Name: food_entry_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.food_entry_items (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    food_entry_id uuid NOT NULL,
    food_id uuid NOT NULL,
    portion_value numeric(10,2) NOT NULL,
    portion_unit character varying(50) NOT NULL,
    source_type character varying(50) DEFAULT 'manual'::character varying NOT NULL,
    ai_confidence character varying(20),
    ai_assumptions text,
    calculated_nutrients jsonb,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_items_confidence CHECK ((((ai_confidence)::text = ANY ((ARRAY['low'::character varying, 'medium'::character varying, 'high'::character varying])::text[])) OR (ai_confidence IS NULL)))
);


--
-- Name: food_nutrients; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.food_nutrients (
    food_id uuid NOT NULL,
    nutrient_code character varying(20) NOT NULL,
    amount_per_100g numeric(10,2) NOT NULL,
    unit character varying(50) NOT NULL,
    data_quality character varying(50) NOT NULL,
    source character varying(50) NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_nutrients_quality CHECK (((data_quality)::text = ANY ((ARRAY['verified_database'::character varying, 'label_ocr_confirmed'::character varying, 'label_ocr_unconfirmed'::character varying, 'ai_estimate'::character varying, 'missing'::character varying])::text[])))
);


--
-- Name: foods; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.foods (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    canonical_name character varying(512) NOT NULL,
    brand character varying(256),
    barcode character varying(50),
    barcode_type character varying(20),
    source character varying(50) NOT NULL,
    source_id character varying(256),
    source_country character varying(10),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_archived boolean DEFAULT false NOT NULL,
    CONSTRAINT check_foods_barcode_type CHECK ((((barcode_type)::text = ANY ((ARRAY['ean13'::character varying, 'upc'::character varying, 'ean8'::character varying])::text[])) OR (barcode_type IS NULL))),
    CONSTRAINT check_foods_source CHECK (((source)::text = ANY ((ARRAY['usda'::character varying, 'crdb'::character varying, 'label_ocr'::character varying, 'user_custom'::character varying, 'ai_estimate'::character varying])::text[])))
);


--
-- Name: goals; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.goals (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    goal_type character varying(50) NOT NULL,
    target_weight_kg numeric(6,2),
    target_date date,
    calorie_target integer,
    macro_targets jsonb,
    algorithm_version character varying(50) DEFAULT 'tdee_v1'::character varying NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_goals_type CHECK (((goal_type)::text = ANY ((ARRAY['weight_loss'::character varying, 'muscle_gain'::character varying, 'recomposition'::character varying, 'maintain'::character varying])::text[])))
);


--
-- Name: group_members; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.group_members (
    group_id uuid NOT NULL,
    user_id uuid NOT NULL,
    role character varying(50) NOT NULL,
    joined_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    visibility_settings jsonb,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_group_members_role CHECK (((role)::text = ANY ((ARRAY['owner'::character varying, 'admin'::character varying, 'member'::character varying])::text[])))
);


--
-- Name: groups; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.groups (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    name character varying(256) NOT NULL,
    owner_id uuid NOT NULL,
    status character varying(50) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    deleted_at timestamp with time zone,
    CONSTRAINT check_groups_status CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'archived'::character varying, 'deleted'::character varying])::text[])))
);


--
-- Name: health_checks; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.health_checks (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    "timestamp" timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    endpoint_url character varying(256) NOT NULL,
    status_code integer NOT NULL,
    latency_ms integer NOT NULL,
    available_models_count integer,
    error_msg text
);


--
-- Name: invites; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.invites (
    token_hash character varying(64) NOT NULL,
    group_id uuid NOT NULL,
    role character varying(50) DEFAULT 'member'::character varying NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    max_uses integer,
    uses_count integer DEFAULT 0 NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    used_at timestamp with time zone,
    revoked_at timestamp with time zone,
    CONSTRAINT check_invites_role CHECK (((role)::text = ANY ((ARRAY['admin'::character varying, 'member'::character varying])::text[])))
);


--
-- Name: media_objects; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.media_objects (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    mime_type character varying(50) NOT NULL,
    size_encrypted_bytes integer NOT NULL,
    size_original_bytes integer NOT NULL,
    hash_sha256 character varying(64) NOT NULL,
    nonce_hex character varying(32) NOT NULL,
    retention_until timestamp with time zone NOT NULL,
    deleted_at timestamp with time zone,
    soft_deleted boolean DEFAULT false NOT NULL,
    thumbnail_id uuid,
    purpose character varying(100) NOT NULL,
    ai_analysis_job_id uuid,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: notification_preferences; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.notification_preferences (
    user_id uuid NOT NULL,
    notification_type character varying(100) NOT NULL,
    enabled boolean DEFAULT true NOT NULL,
    local_time time without time zone,
    weekdays jsonb,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: plan_days; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.plan_days (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    plan_id uuid NOT NULL,
    day_number integer NOT NULL,
    name character varying(100),
    focus character varying(100),
    is_rest_day boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: plan_exercises; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.plan_exercises (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    plan_day_id uuid NOT NULL,
    exercise_id uuid NOT NULL,
    sets integer DEFAULT 3 NOT NULL,
    reps integer,
    weight_kg numeric(6,2),
    duration_seconds integer,
    rest_seconds integer DEFAULT 60 NOT NULL,
    "order" integer NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: profiles; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.profiles (
    user_id uuid NOT NULL,
    height_cm numeric(5,2),
    date_of_birth date,
    activity_level character varying(50),
    weight_unit character varying(10) DEFAULT 'kg'::character varying NOT NULL,
    volume_unit character varying(10) DEFAULT 'ml'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_profiles_activity CHECK ((((activity_level)::text = ANY ((ARRAY['sedentary'::character varying, 'light'::character varying, 'moderate'::character varying, 'very_active'::character varying, 'extra_active'::character varying])::text[])) OR (activity_level IS NULL))),
    CONSTRAINT check_profiles_volume_unit CHECK (((volume_unit)::text = ANY ((ARRAY['ml'::character varying, 'fl_oz'::character varying])::text[]))),
    CONSTRAINT check_profiles_weight_unit CHECK (((weight_unit)::text = ANY ((ARRAY['kg'::character varying, 'lb'::character varying])::text[])))
);


--
-- Name: recipe_ingredients; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recipe_ingredients (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    recipe_id uuid NOT NULL,
    food_id uuid NOT NULL,
    amount numeric(10,2) NOT NULL,
    unit character varying(50) NOT NULL,
    ingredient_order integer NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: recipes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recipes (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    name character varying(256) NOT NULL,
    serving_count numeric(10,2) DEFAULT 1.0 NOT NULL,
    instructions text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_deleted boolean DEFAULT false NOT NULL
);


--
-- Name: recovery_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recovery_logs (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    logged_at timestamp with time zone NOT NULL,
    sleep_hours numeric(4,2),
    sleep_quality integer,
    stress_level integer,
    mood character varying(50),
    hydration_ml integer,
    soreness_level integer,
    notes text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_deleted boolean DEFAULT false NOT NULL,
    CONSTRAINT check_recovery_mood CHECK ((((mood)::text = ANY ((ARRAY['excellent'::character varying, 'good'::character varying, 'neutral'::character varying, 'poor'::character varying])::text[])) OR (mood IS NULL)))
);


--
-- Name: training_plans; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.training_plans (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    name character varying(256) NOT NULL,
    description text,
    plan_type character varying(50) NOT NULL,
    duration_days integer DEFAULT 28 NOT NULL,
    difficulty character varying(50) DEFAULT 'intermediate'::character varying NOT NULL,
    target_goal character varying(100),
    is_active boolean DEFAULT false NOT NULL,
    is_prebuilt boolean DEFAULT false NOT NULL,
    metadata jsonb,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_plans_type CHECK (((plan_type)::text = ANY ((ARRAY['strength'::character varying, 'cardio'::character varying, 'hypertrophy'::character varying, 'endurance'::character varying, 'custom'::character varying])::text[])))
);


--
-- Name: user_settings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.user_settings (
    user_id uuid NOT NULL,
    theme character varying(20) DEFAULT 'auto'::character varying NOT NULL,
    locale character varying(10) DEFAULT 'en'::character varying NOT NULL,
    timezone character varying(50) DEFAULT 'UTC'::character varying NOT NULL,
    quiet_hours_start time without time zone,
    quiet_hours_end time without time zone,
    privacy_flags jsonb,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT check_settings_theme CHECK (((theme)::text = ANY ((ARRAY['light'::character varying, 'dark'::character varying, 'auto'::character varying])::text[])))
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    telegram_id bigint NOT NULL,
    username character varying(256),
    first_name character varying(256),
    status character varying(50) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    deleted_at timestamp with time zone,
    CONSTRAINT check_users_status CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'suspended'::character varying, 'deleted'::character varying])::text[])))
);


--
-- Name: water_entries; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.water_entries (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    logged_at timestamp with time zone NOT NULL,
    volume_ml integer NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_deleted boolean DEFAULT false NOT NULL
);


--
-- Name: weight_entries; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.weight_entries (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    measured_at timestamp with time zone NOT NULL,
    weight_kg numeric(6,2) NOT NULL,
    source character varying(50) DEFAULT 'manual'::character varying NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_deleted boolean DEFAULT false NOT NULL,
    CONSTRAINT check_weight_source CHECK (((source)::text = ANY ((ARRAY['manual'::character varying, 'apple_health'::character varying, 'google_fit'::character varying])::text[])))
);


--
-- Name: workout_exercises; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.workout_exercises (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    workout_id uuid NOT NULL,
    exercise_id uuid NOT NULL,
    sets integer DEFAULT 3 NOT NULL,
    reps integer,
    weight_kg numeric(6,2),
    duration_seconds integer,
    distance_km numeric(8,2),
    rest_seconds integer DEFAULT 60 NOT NULL,
    notes text,
    "order" integer DEFAULT 1 NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: workouts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.workouts (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    plan_id uuid,
    started_at timestamp with time zone NOT NULL,
    completed_at timestamp with time zone,
    duration_minutes integer,
    intensity character varying(50) DEFAULT 'moderate'::character varying NOT NULL,
    notes text,
    calories_burned integer,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_deleted boolean DEFAULT false NOT NULL,
    CONSTRAINT check_workouts_intensity CHECK (((intensity)::text = ANY ((ARRAY['low'::character varying, 'moderate'::character varying, 'high'::character varying, 'very_high'::character varying])::text[])))
);


--
-- Name: ai_interactions ai_interactions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_interactions
    ADD CONSTRAINT ai_interactions_pkey PRIMARY KEY (id);


--
-- Name: ai_jobs ai_jobs_idempotency_key_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_jobs
    ADD CONSTRAINT ai_jobs_idempotency_key_key UNIQUE (idempotency_key);


--
-- Name: ai_jobs ai_jobs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_jobs
    ADD CONSTRAINT ai_jobs_pkey PRIMARY KEY (id);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: audit_events audit_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_events
    ADD CONSTRAINT audit_events_pkey PRIMARY KEY (id);


--
-- Name: body_measurements body_measurements_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.body_measurements
    ADD CONSTRAINT body_measurements_pkey PRIMARY KEY (id);


--
-- Name: body_scans body_scans_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.body_scans
    ADD CONSTRAINT body_scans_pkey PRIMARY KEY (id);


--
-- Name: consents consents_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.consents
    ADD CONSTRAINT consents_pkey PRIMARY KEY (id);


--
-- Name: exercises exercises_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.exercises
    ADD CONSTRAINT exercises_pkey PRIMARY KEY (id);


--
-- Name: food_entries food_entries_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.food_entries
    ADD CONSTRAINT food_entries_pkey PRIMARY KEY (id);


--
-- Name: food_entry_items food_entry_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.food_entry_items
    ADD CONSTRAINT food_entry_items_pkey PRIMARY KEY (id);


--
-- Name: food_nutrients food_nutrients_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.food_nutrients
    ADD CONSTRAINT food_nutrients_pkey PRIMARY KEY (food_id, nutrient_code);


--
-- Name: foods foods_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.foods
    ADD CONSTRAINT foods_pkey PRIMARY KEY (id);


--
-- Name: goals goals_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.goals
    ADD CONSTRAINT goals_pkey PRIMARY KEY (id);


--
-- Name: group_members group_members_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.group_members
    ADD CONSTRAINT group_members_pkey PRIMARY KEY (group_id, user_id);


--
-- Name: groups groups_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.groups
    ADD CONSTRAINT groups_pkey PRIMARY KEY (id);


--
-- Name: health_checks health_checks_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.health_checks
    ADD CONSTRAINT health_checks_pkey PRIMARY KEY (id);


--
-- Name: invites invites_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invites
    ADD CONSTRAINT invites_pkey PRIMARY KEY (token_hash);


--
-- Name: media_objects media_objects_hash_sha256_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.media_objects
    ADD CONSTRAINT media_objects_hash_sha256_key UNIQUE (hash_sha256);


--
-- Name: media_objects media_objects_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.media_objects
    ADD CONSTRAINT media_objects_pkey PRIMARY KEY (id);


--
-- Name: notification_preferences notification_preferences_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notification_preferences
    ADD CONSTRAINT notification_preferences_pkey PRIMARY KEY (user_id, notification_type);


--
-- Name: plan_days plan_days_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.plan_days
    ADD CONSTRAINT plan_days_pkey PRIMARY KEY (id);


--
-- Name: plan_exercises plan_exercises_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.plan_exercises
    ADD CONSTRAINT plan_exercises_pkey PRIMARY KEY (id);


--
-- Name: profiles profiles_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.profiles
    ADD CONSTRAINT profiles_pkey PRIMARY KEY (user_id);


--
-- Name: recipe_ingredients recipe_ingredients_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recipe_ingredients
    ADD CONSTRAINT recipe_ingredients_pkey PRIMARY KEY (id);


--
-- Name: recipes recipes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recipes
    ADD CONSTRAINT recipes_pkey PRIMARY KEY (id);


--
-- Name: recovery_logs recovery_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recovery_logs
    ADD CONSTRAINT recovery_logs_pkey PRIMARY KEY (id);


--
-- Name: training_plans training_plans_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.training_plans
    ADD CONSTRAINT training_plans_pkey PRIMARY KEY (id);


--
-- Name: users uq_users_telegram_id; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT uq_users_telegram_id UNIQUE (telegram_id);


--
-- Name: user_settings user_settings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_settings
    ADD CONSTRAINT user_settings_pkey PRIMARY KEY (user_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: water_entries water_entries_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.water_entries
    ADD CONSTRAINT water_entries_pkey PRIMARY KEY (id);


--
-- Name: weight_entries weight_entries_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.weight_entries
    ADD CONSTRAINT weight_entries_pkey PRIMARY KEY (id);


--
-- Name: workout_exercises workout_exercises_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workout_exercises
    ADD CONSTRAINT workout_exercises_pkey PRIMARY KEY (id);


--
-- Name: workouts workouts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workouts
    ADD CONSTRAINT workouts_pkey PRIMARY KEY (id);


--
-- Name: ix_audit_actor_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_actor_date ON public.audit_events USING btree (actor_id, created_at);


--
-- Name: ix_audit_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_created ON public.audit_events USING btree (created_at);


--
-- Name: ix_audit_entity; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_entity ON public.audit_events USING btree (entity_type, created_at);


--
-- Name: ix_consents_user_type; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_consents_user_type ON public.consents USING btree (user_id, consent_type);


--
-- Name: ix_entries_deleted; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_entries_deleted ON public.food_entries USING btree (is_deleted, deleted_at);


--
-- Name: ix_entries_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_entries_user_date ON public.food_entries USING btree (user_id, eaten_at);


--
-- Name: ix_exercises_name; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_exercises_name ON public.exercises USING btree (name);


--
-- Name: ix_foods_barcode; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_foods_barcode ON public.foods USING btree (barcode);


--
-- Name: ix_foods_name; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_foods_name ON public.foods USING btree (canonical_name);


--
-- Name: ix_foods_source; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_foods_source ON public.foods USING btree (source);


--
-- Name: ix_goals_user_active; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_goals_user_active ON public.goals USING btree (user_id, is_active);


--
-- Name: ix_group_members_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_group_members_user ON public.group_members USING btree (user_id);


--
-- Name: ix_groups_owner; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_groups_owner ON public.groups USING btree (owner_id);


--
-- Name: ix_groups_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_groups_status ON public.groups USING btree (status);


--
-- Name: ix_health_timestamp; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_health_timestamp ON public.health_checks USING btree ("timestamp");


--
-- Name: ix_ingredients_recipe; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ingredients_recipe ON public.recipe_ingredients USING btree (recipe_id);


--
-- Name: ix_interactions_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_interactions_user_date ON public.ai_interactions USING btree (user_id, created_at);


--
-- Name: ix_invites_group_expires; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_invites_group_expires ON public.invites USING btree (group_id, expires_at);


--
-- Name: ix_invites_revoked; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_invites_revoked ON public.invites USING btree (revoked_at);


--
-- Name: ix_items_entry_food; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_items_entry_food ON public.food_entry_items USING btree (food_entry_id, food_id);


--
-- Name: ix_jobs_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_jobs_created ON public.ai_jobs USING btree (created_at);


--
-- Name: ix_jobs_idempotency; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_jobs_idempotency ON public.ai_jobs USING btree (idempotency_key);


--
-- Name: ix_jobs_user_type; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_jobs_user_type ON public.ai_jobs USING btree (user_id, task_type, status);


--
-- Name: ix_measurements_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_measurements_user_date ON public.body_measurements USING btree (user_id, measured_at);


--
-- Name: ix_media_deleted; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_media_deleted ON public.media_objects USING btree (soft_deleted, retention_until);


--
-- Name: ix_media_hash; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_media_hash ON public.media_objects USING btree (hash_sha256);


--
-- Name: ix_media_user_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_media_user_created ON public.media_objects USING btree (user_id, created_at);


--
-- Name: ix_nutrients_code; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_nutrients_code ON public.food_nutrients USING btree (nutrient_code);


--
-- Name: ix_plan_days_plan; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_plan_days_plan ON public.plan_days USING btree (plan_id);


--
-- Name: ix_plan_exercises_day; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_plan_exercises_day ON public.plan_exercises USING btree (plan_day_id);


--
-- Name: ix_plans_user_active; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_plans_user_active ON public.training_plans USING btree (user_id, is_active);


--
-- Name: ix_recipes_user; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_recipes_user ON public.recipes USING btree (user_id);


--
-- Name: ix_recovery_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_recovery_user_date ON public.recovery_logs USING btree (user_id, logged_at);


--
-- Name: ix_scans_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_scans_status ON public.body_scans USING btree (status);


--
-- Name: ix_scans_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_scans_user_date ON public.body_scans USING btree (user_id, created_at);


--
-- Name: ix_users_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_users_created_at ON public.users USING btree (created_at);


--
-- Name: ix_users_deleted_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_users_deleted_at ON public.users USING btree (deleted_at);


--
-- Name: ix_users_telegram_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_users_telegram_id ON public.users USING btree (telegram_id);


--
-- Name: ix_water_deleted; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_water_deleted ON public.water_entries USING btree (is_deleted);


--
-- Name: ix_water_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_water_user_date ON public.water_entries USING btree (user_id, logged_at);


--
-- Name: ix_weight_deleted; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_weight_deleted ON public.weight_entries USING btree (is_deleted);


--
-- Name: ix_weight_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_weight_user_date ON public.weight_entries USING btree (user_id, measured_at);


--
-- Name: ix_workout_exercises_workout; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_workout_exercises_workout ON public.workout_exercises USING btree (workout_id);


--
-- Name: ix_workouts_user_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_workouts_user_date ON public.workouts USING btree (user_id, started_at);


--
-- Name: uq_foods_barcode; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_foods_barcode ON public.foods USING btree (barcode, barcode_type) WHERE (barcode IS NOT NULL);


--
-- Name: ai_interactions ai_interactions_ai_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_interactions
    ADD CONSTRAINT ai_interactions_ai_job_id_fkey FOREIGN KEY (ai_job_id) REFERENCES public.ai_jobs(id) ON DELETE SET NULL;


--
-- Name: ai_interactions ai_interactions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_interactions
    ADD CONSTRAINT ai_interactions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: ai_jobs ai_jobs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ai_jobs
    ADD CONSTRAINT ai_jobs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: audit_events audit_events_actor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_events
    ADD CONSTRAINT audit_events_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: body_measurements body_measurements_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.body_measurements
    ADD CONSTRAINT body_measurements_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: body_scans body_scans_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.body_scans
    ADD CONSTRAINT body_scans_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: consents consents_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.consents
    ADD CONSTRAINT consents_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: body_scans fk_scans_back; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.body_scans
    ADD CONSTRAINT fk_scans_back FOREIGN KEY (back_photo_id) REFERENCES public.media_objects(id) ON DELETE SET NULL;


--
-- Name: body_scans fk_scans_front; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.body_scans
    ADD CONSTRAINT fk_scans_front FOREIGN KEY (front_photo_id) REFERENCES public.media_objects(id) ON DELETE SET NULL;


--
-- Name: body_scans fk_scans_side; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.body_scans
    ADD CONSTRAINT fk_scans_side FOREIGN KEY (side_photo_id) REFERENCES public.media_objects(id) ON DELETE SET NULL;


--
-- Name: food_entries food_entries_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.food_entries
    ADD CONSTRAINT food_entries_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: food_entry_items food_entry_items_food_entry_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.food_entry_items
    ADD CONSTRAINT food_entry_items_food_entry_id_fkey FOREIGN KEY (food_entry_id) REFERENCES public.food_entries(id) ON DELETE CASCADE;


--
-- Name: food_entry_items food_entry_items_food_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.food_entry_items
    ADD CONSTRAINT food_entry_items_food_id_fkey FOREIGN KEY (food_id) REFERENCES public.foods(id);


--
-- Name: food_nutrients food_nutrients_food_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.food_nutrients
    ADD CONSTRAINT food_nutrients_food_id_fkey FOREIGN KEY (food_id) REFERENCES public.foods(id) ON DELETE CASCADE;


--
-- Name: goals goals_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.goals
    ADD CONSTRAINT goals_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: group_members group_members_group_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.group_members
    ADD CONSTRAINT group_members_group_id_fkey FOREIGN KEY (group_id) REFERENCES public.groups(id) ON DELETE CASCADE;


--
-- Name: group_members group_members_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.group_members
    ADD CONSTRAINT group_members_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: groups groups_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.groups
    ADD CONSTRAINT groups_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: invites invites_group_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invites
    ADD CONSTRAINT invites_group_id_fkey FOREIGN KEY (group_id) REFERENCES public.groups(id) ON DELETE CASCADE;


--
-- Name: media_objects media_objects_ai_analysis_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.media_objects
    ADD CONSTRAINT media_objects_ai_analysis_job_id_fkey FOREIGN KEY (ai_analysis_job_id) REFERENCES public.ai_jobs(id) ON DELETE SET NULL;


--
-- Name: media_objects media_objects_thumbnail_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.media_objects
    ADD CONSTRAINT media_objects_thumbnail_id_fkey FOREIGN KEY (thumbnail_id) REFERENCES public.media_objects(id) ON DELETE SET NULL;


--
-- Name: media_objects media_objects_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.media_objects
    ADD CONSTRAINT media_objects_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: notification_preferences notification_preferences_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notification_preferences
    ADD CONSTRAINT notification_preferences_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: plan_days plan_days_plan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.plan_days
    ADD CONSTRAINT plan_days_plan_id_fkey FOREIGN KEY (plan_id) REFERENCES public.training_plans(id) ON DELETE CASCADE;


--
-- Name: plan_exercises plan_exercises_exercise_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.plan_exercises
    ADD CONSTRAINT plan_exercises_exercise_id_fkey FOREIGN KEY (exercise_id) REFERENCES public.exercises(id);


--
-- Name: plan_exercises plan_exercises_plan_day_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.plan_exercises
    ADD CONSTRAINT plan_exercises_plan_day_id_fkey FOREIGN KEY (plan_day_id) REFERENCES public.plan_days(id) ON DELETE CASCADE;


--
-- Name: profiles profiles_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.profiles
    ADD CONSTRAINT profiles_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: recipe_ingredients recipe_ingredients_food_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recipe_ingredients
    ADD CONSTRAINT recipe_ingredients_food_id_fkey FOREIGN KEY (food_id) REFERENCES public.foods(id);


--
-- Name: recipe_ingredients recipe_ingredients_recipe_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recipe_ingredients
    ADD CONSTRAINT recipe_ingredients_recipe_id_fkey FOREIGN KEY (recipe_id) REFERENCES public.recipes(id) ON DELETE CASCADE;


--
-- Name: recipes recipes_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recipes
    ADD CONSTRAINT recipes_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: recovery_logs recovery_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recovery_logs
    ADD CONSTRAINT recovery_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: training_plans training_plans_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.training_plans
    ADD CONSTRAINT training_plans_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: user_settings user_settings_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.user_settings
    ADD CONSTRAINT user_settings_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: water_entries water_entries_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.water_entries
    ADD CONSTRAINT water_entries_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: weight_entries weight_entries_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.weight_entries
    ADD CONSTRAINT weight_entries_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: workout_exercises workout_exercises_exercise_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workout_exercises
    ADD CONSTRAINT workout_exercises_exercise_id_fkey FOREIGN KEY (exercise_id) REFERENCES public.exercises(id);


--
-- Name: workout_exercises workout_exercises_workout_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workout_exercises
    ADD CONSTRAINT workout_exercises_workout_id_fkey FOREIGN KEY (workout_id) REFERENCES public.workouts(id) ON DELETE CASCADE;


--
-- Name: workouts workouts_plan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workouts
    ADD CONSTRAINT workouts_plan_id_fkey FOREIGN KEY (plan_id) REFERENCES public.training_plans(id);


--
-- Name: workouts workouts_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workouts
    ADD CONSTRAINT workouts_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict AA1NZongTNL6EvtWc4sGwHyXWs7MTubtcLH6QLWDKaPLUWMXqKQDboV9sckzmUn

