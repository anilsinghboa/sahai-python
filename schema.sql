Async URL: postgresql+asyncpg://localhost/wabot_db
BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> a2f3594362bc

DROP INDEX idx_message_logs_org;

DROP TABLE message_logs;

DROP TABLE conversation_custom_field_definitions;

DROP INDEX idx_knowledge_chunks_embedding;

DROP TABLE knowledge_chunks;

DROP INDEX idx_whatsapp_templates_org;

DROP TABLE whatsapp_templates;

DROP TABLE nano_tasks;

ALTER TABLE ai_configurations DROP CONSTRAINT ai_configurations_organization_id_key;

DROP INDEX idx_blogs_published;

DROP INDEX idx_blogs_slug;

DROP INDEX idx_conv_assign_history_conv;

ALTER TABLE conversation_assignment_history DROP CONSTRAINT conversation_assignment_history_assigned_to_fkey;

ALTER TABLE conversation_assignment_history DROP CONSTRAINT conversation_assignment_history_assigned_by_fkey;

ALTER TABLE conversation_assignment_history ADD FOREIGN KEY(assigned_to) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE conversation_assignment_history ADD FOREIGN KEY(assigned_by) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE conversation_notes ALTER COLUMN conversation_id DROP NOT NULL;

ALTER TABLE conversations ALTER COLUMN reply_mode TYPE VARCHAR(255);

ALTER TABLE conversations ALTER COLUMN rule_state TYPE JSON;

ALTER TABLE conversations ALTER COLUMN last_customer_message_at TYPE TIMESTAMP WITHOUT TIME ZONE;

ALTER TABLE conversations ALTER COLUMN custom_fields TYPE JSON;

ALTER TABLE conversations DROP CONSTRAINT unique_customer_per_org;

ALTER TABLE conversations DROP CONSTRAINT conversations_campaign_id_fkey;

DROP INDEX uq_customers_org_phone_deleted;

ALTER TABLE customers DROP COLUMN instagram_id;

ALTER TABLE customers DROP COLUMN telegram_chat_id;

DROP INDEX idx_kd_content_fts;

ALTER TABLE knowledge_documents DROP COLUMN content;

ALTER TABLE leads ALTER COLUMN data TYPE JSON;

ALTER TABLE leads ALTER COLUMN rule_state TYPE JSON;

DROP INDEX idx_leads_created_at;

DROP INDEX idx_leads_data;

DROP INDEX idx_leads_intent;

DROP INDEX idx_leads_lead_score;

DROP INDEX idx_leads_sentiment;

DROP INDEX idx_leads_status;

DROP INDEX idx_leads_urgency;

ALTER TABLE leads DROP CONSTRAINT fk_leads_merged_into;

ALTER TABLE leads DROP CONSTRAINT leads_assigned_to_fkey;

ALTER TABLE leads DROP CONSTRAINT fk_leads_campaign;

ALTER TABLE leads ADD FOREIGN KEY(assigned_to) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE leads ADD FOREIGN KEY(campaign_id) REFERENCES campaigns (id);

ALTER TABLE leads DROP COLUMN budget_range;

ALTER TABLE leads DROP COLUMN merged_into_id;

DROP INDEX idx_messages_channel;

DROP INDEX idx_messages_status;

ALTER TABLE messages DROP COLUMN external_id;

ALTER TABLE messages DROP COLUMN channel;

ALTER TABLE organization_channels ALTER COLUMN organization_id DROP NOT NULL;

ALTER TABLE organization_channels ALTER COLUMN config TYPE JSON;

ALTER TABLE organization_channels ALTER COLUMN config DROP NOT NULL;

DROP INDEX idx_org_channels_org;

DROP INDEX idx_org_channels_type;

ALTER TABLE organization_prompts ALTER COLUMN organization_id DROP NOT NULL;

DROP INDEX idx_org_prompts_org;

DROP INDEX idx_organizations_partner_id;

ALTER TABLE organizations ADD UNIQUE (whatsapp_phone_number);

ALTER TABLE organizations DROP CONSTRAINT organizations_created_by_fkey;

ALTER TABLE organizations DROP CONSTRAINT organizations_partner_id_fkey;

ALTER TABLE organizations ADD FOREIGN KEY(partner_id) REFERENCES partners (id);

ALTER TABLE organizations DROP COLUMN marketing_message_count;

ALTER TABLE organizations DROP COLUMN utility_message_count;

ALTER TABLE organizations DROP COLUMN created_by;

ALTER TABLE organizations DROP COLUMN last_count_reset;

DROP INDEX idx_partners_user_id;

ALTER TABLE partners ADD UNIQUE (user_id);

ALTER TABLE tags ALTER COLUMN organization_id DROP NOT NULL;

ALTER TABLE users ALTER COLUMN last_login TYPE TIMESTAMP WITH TIME ZONE;

ALTER TABLE users ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE;

ALTER TABLE users ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE;

ALTER TABLE users ADD FOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE;

INSERT INTO alembic_version (version_num) VALUES ('a2f3594362bc') RETURNING alembic_version.version_num;

-- Running upgrade a2f3594362bc -> 04931066a40e

ALTER TABLE leads ADD COLUMN sentiment_score FLOAT;

ALTER TABLE leads ADD COLUMN intent_label VARCHAR(50);

ALTER TABLE leads ADD COLUMN embedding BYTEA;

ALTER TABLE leads ADD COLUMN last_scored_at TIMESTAMP WITHOUT TIME ZONE;

ALTER TABLE leads ADD COLUMN duplicate_checked BOOLEAN;

ALTER TABLE leads ADD COLUMN merged_into_id UUID;

ALTER TABLE leads ADD CONSTRAINT fk_leads_merged_into FOREIGN KEY(merged_into_id) REFERENCES leads (id) ON DELETE SET NULL;

UPDATE alembic_version SET version_num='04931066a40e' WHERE alembic_version.version_num = 'a2f3594362bc';

-- Running upgrade 04931066a40e -> 465f0991dc33

UPDATE alembic_version SET version_num='465f0991dc33' WHERE alembic_version.version_num = '04931066a40e';

-- Running upgrade 04931066a40e -> 0c0600ec9a08

CREATE TABLE IF NOT EXISTS conversation_memories (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
            facts JSONB,
            last_summary TEXT,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
        );

CREATE INDEX IF NOT EXISTS idx_leads_lead_score ON leads(lead_score);

INSERT INTO alembic_version (version_num) VALUES ('0c0600ec9a08') RETURNING alembic_version.version_num;

-- Running upgrade 0c0600ec9a08, 465f0991dc33 -> 393fe506336c

DELETE FROM alembic_version WHERE alembic_version.version_num = '0c0600ec9a08';

UPDATE alembic_version SET version_num='393fe506336c' WHERE alembic_version.version_num = '465f0991dc33';

-- Running upgrade 04931066a40e -> 2026_05_23_msg_order

ALTER TABLE messages ADD COLUMN whatsapp_timestamp INTEGER;

ALTER TABLE messages ADD COLUMN sort_timestamp TIMESTAMP WITH TIME ZONE;

ALTER TABLE messages ADD CONSTRAINT uq_messages_whatsapp_id UNIQUE (whatsapp_message_id);

CREATE INDEX ix_messages_sort_timestamp ON messages (sort_timestamp);

CREATE INDEX ix_messages_conversation_sort ON messages (conversation_id, sort_timestamp);

UPDATE messages 
    SET 
        sort_timestamp = COALESCE(created_at, NOW()),
        whatsapp_timestamp = EXTRACT(EPOCH FROM COALESCE(created_at, NOW()))::bigint
    WHERE sort_timestamp IS NULL;;

ALTER TABLE messages ALTER COLUMN sort_timestamp SET NOT NULL;

ALTER TABLE messages ALTER COLUMN whatsapp_timestamp SET NOT NULL;

INSERT INTO alembic_version (version_num) VALUES ('2026_05_23_msg_order') RETURNING alembic_version.version_num;

-- Running upgrade 2026_05_23_msg_order -> 2026_05_23_booking_reminder

ALTER TABLE bookings ADD COLUMN reminder_sent BOOLEAN DEFAULT false NOT NULL;

UPDATE alembic_version SET version_num='2026_05_23_booking_reminder' WHERE alembic_version.version_num = '2026_05_23_msg_order';

-- Running upgrade 2026_05_23_msg_order, 393fe506336c -> 592a9ea7fd13

UPDATE alembic_version SET version_num='592a9ea7fd13' WHERE alembic_version.version_num = '393fe506336c';

-- Running upgrade 2026_05_23_booking_reminder, 592a9ea7fd13 -> e9a91a1947c0

DELETE FROM alembic_version WHERE alembic_version.version_num = '2026_05_23_booking_reminder';

UPDATE alembic_version SET version_num='e9a91a1947c0' WHERE alembic_version.version_num = '592a9ea7fd13';

-- Running upgrade 2026_05_23_booking_reminder -> 2026_05_24_booking_lead_id

ALTER TABLE bookings ADD COLUMN lead_id UUID;

ALTER TABLE bookings ADD FOREIGN KEY(lead_id) REFERENCES leads (id) ON DELETE SET NULL;

CREATE INDEX ix_bookings_lead_id ON bookings (lead_id);

INSERT INTO alembic_version (version_num) VALUES ('2026_05_24_booking_lead_id') RETURNING alembic_version.version_num;

-- Running upgrade 2026_05_24_booking_lead_id, e9a91a1947c0 -> e857770a8370

DELETE FROM alembic_version WHERE alembic_version.version_num = '2026_05_24_booking_lead_id';

UPDATE alembic_version SET version_num='e857770a8370' WHERE alembic_version.version_num = 'e9a91a1947c0';

COMMIT;

