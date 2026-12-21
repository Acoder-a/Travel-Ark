-- 智慧旅游网后台管理系统标准建表脚本（兼容 MySQL 8.0 & SQLite）
CREATE DATABASE IF NOT EXISTS travel_admin DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE travel_admin;

CREATE TABLE IF NOT EXISTS sys_user (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(64) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  nickname VARCHAR(64) NOT NULL,
  role VARCHAR(16) NOT NULL DEFAULT 'USER',
  status TINYINT NOT NULL DEFAULT 1,
  created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS scenic_spot (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(120) NOT NULL,
  city VARCHAR(64) NOT NULL,
  category VARCHAR(32) NOT NULL,
  address VARCHAR(255) DEFAULT '',
  lng DOUBLE,
  lat DOUBLE,
  ticket_price DECIMAL(10,2) NOT NULL DEFAULT 0,
  open_hours VARCHAR(64) DEFAULT '08:30-17:30',
  rating DOUBLE NOT NULL DEFAULT 4.5,
  view_count INT NOT NULL DEFAULT 0,
  favorite_count INT NOT NULL DEFAULT 0,
  hot_score DOUBLE NOT NULL DEFAULT 90.0,
  cover_url TEXT,
  description TEXT,
  ai_recommend_reason TEXT,
  status TINYINT NOT NULL DEFAULT 1,
  created_at VARCHAR(40) NOT NULL,
  INDEX idx_spot_city_cat (city, category),
  INDEX idx_spot_hot (hot_score DESC)
);

CREATE TABLE IF NOT EXISTS travel_advice (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  destination VARCHAR(64) NOT NULL,
  days INT NOT NULL DEFAULT 3,
  people INT NOT NULL DEFAULT 2,
  budget DECIMAL(10,2) NOT NULL DEFAULT 3000,
  preferences VARCHAR(255) DEFAULT '',
  summary TEXT,
  plan_json LONGTEXT NOT NULL,
  source_mode VARCHAR(32) NOT NULL DEFAULT 'AI_QWEN',
  created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS travel_share (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  spot_id BIGINT NULL,
  title VARCHAR(120) NOT NULL,
  content LONGTEXT NOT NULL,
  ai_summary TEXT,
  tags VARCHAR(255) DEFAULT '',
  images_json TEXT,
  like_count INT NOT NULL DEFAULT 0,
  view_count INT NOT NULL DEFAULT 0,
  audit_status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
  is_pinned TINYINT NOT NULL DEFAULT 0,
  created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS travel_share_comment (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  share_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  content VARCHAR(500) NOT NULL,
  created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_call_log (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NULL,
  scene VARCHAR(32) NOT NULL,
  model_name VARCHAR(64) NOT NULL,
  duration_ms INT NOT NULL DEFAULT 0,
  status VARCHAR(16) NOT NULL DEFAULT 'succeeded',
  created_at VARCHAR(40) NOT NULL
);
