-- Schema สำหรับ PostgreSQL / Supabase (สร้างจาก backend/app/models.py)
-- วิธีใช้: Supabase Dashboard > SQL Editor > วางทั้งไฟล์แล้ว Run
-- หมายเหตุ: Backend สร้างตารางให้อัตโนมัติอยู่แล้วเมื่อรันครั้งแรก ไฟล์นี้ใช้ประกอบเอกสาร/ติดตั้งด้วยมือ

CREATE TABLE coverage (
	coverage_id SERIAL NOT NULL, 
	name VARCHAR(50) NOT NULL, 
	type VARCHAR(30) NOT NULL, 
	excess NUMERIC(10, 2) NOT NULL, 
	daily_price NUMERIC(10, 2) NOT NULL, 
	description TEXT NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	PRIMARY KEY (coverage_id)
);

CREATE TABLE customers (
	customer_id SERIAL NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	phone VARCHAR(20) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	id_card VARCHAR(20) NOT NULL, 
	driver_license VARCHAR(30) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (customer_id)
);

CREATE TABLE damage_references (
	reference_id SERIAL NOT NULL, 
	damage_type VARCHAR(50) NOT NULL, 
	severity VARCHAR(30) NOT NULL, 
	description TEXT NOT NULL, 
	price_min NUMERIC(10, 2) NOT NULL, 
	price_max NUMERIC(10, 2) NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (reference_id), 
	UNIQUE (damage_type, severity)
);

CREATE TABLE users (
	user_id SERIAL NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	PRIMARY KEY (user_id)
);
CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE vehicles (
	vehicle_id SERIAL NOT NULL, 
	license_plate VARCHAR(20) NOT NULL, 
	brand VARCHAR(50) NOT NULL, 
	model VARCHAR(50) NOT NULL, 
	year INTEGER NOT NULL, 
	color VARCHAR(30) NOT NULL,
	status VARCHAR(20) NOT NULL,
	daily_price NUMERIC(10, 2) NOT NULL DEFAULT 0,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (vehicle_id),
	UNIQUE (license_plate)
);

CREATE TABLE admins (
	admin_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (admin_id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE TABLE rentals (
	rental_id SERIAL NOT NULL, 
	vehicle_id INTEGER NOT NULL, 
	customer_id INTEGER NOT NULL, 
	coverage_id INTEGER, 
	start_date TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	end_date TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	total_price NUMERIC(10, 2) NOT NULL, 
	access_token VARCHAR(64) NOT NULL, 
	insurance_decided_at TIMESTAMP WITHOUT TIME ZONE, 
	pickup_mileage INTEGER, 
	return_mileage INTEGER, 
	pickup_fuel INTEGER, 
	return_fuel INTEGER, 
	pickup_notes TEXT NOT NULL, 
	return_notes TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (rental_id), 
	FOREIGN KEY(vehicle_id) REFERENCES vehicles (vehicle_id), 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id), 
	FOREIGN KEY(coverage_id) REFERENCES coverage (coverage_id)
);
CREATE UNIQUE INDEX ix_rentals_access_token ON rentals (access_token);

CREATE TABLE staff (
	staff_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	employee_id VARCHAR(30) NOT NULL, 
	position VARCHAR(50) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (staff_id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE, 
	UNIQUE (employee_id)
);

CREATE TABLE inspection_images (
	image_id SERIAL NOT NULL, 
	rental_id INTEGER NOT NULL, 
	staff_id INTEGER, 
	inspection_type VARCHAR(20) NOT NULL, 
	image_url VARCHAR(255) NOT NULL, 
	image_type VARCHAR(30) NOT NULL, 
	angle VARCHAR(50) NOT NULL, 
	taken_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	quality_score FLOAT, 
	quality_note VARCHAR(200) NOT NULL, 
	width INTEGER, 
	height INTEGER, 
	parent_image_id INTEGER, 
	alignment_score FLOAT, 
	PRIMARY KEY (image_id), 
	FOREIGN KEY(rental_id) REFERENCES rentals (rental_id) ON DELETE CASCADE, 
	FOREIGN KEY(staff_id) REFERENCES staff (staff_id), 
	FOREIGN KEY(parent_image_id) REFERENCES inspection_images (image_id)
);
CREATE INDEX ix_inspection_images_rental_id ON inspection_images (rental_id);

CREATE TABLE inspection_reports (
	report_id SERIAL NOT NULL, 
	rental_id INTEGER NOT NULL, 
	report_type VARCHAR(20) NOT NULL, 
	summary TEXT NOT NULL, 
	total_damage NUMERIC(10, 2) NOT NULL, 
	customer_liability NUMERIC(10, 2) NOT NULL, 
	file_url VARCHAR(255) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	confirmed_by_staff_id INTEGER, 
	confirmed_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (report_id), 
	FOREIGN KEY(rental_id) REFERENCES rentals (rental_id) ON DELETE CASCADE, 
	FOREIGN KEY(confirmed_by_staff_id) REFERENCES staff (staff_id)
);
CREATE INDEX ix_inspection_reports_rental_id ON inspection_reports (rental_id);

CREATE TABLE damage_detections (
	detection_id SERIAL NOT NULL, 
	image_id INTEGER NOT NULL, 
	damage_type VARCHAR(50) NOT NULL, 
	bbox_x FLOAT NOT NULL, 
	bbox_y FLOAT NOT NULL, 
	bbox_width FLOAT NOT NULL, 
	bbox_height FLOAT NOT NULL, 
	confidence FLOAT NOT NULL, 
	detected_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	width_mm FLOAT, 
	height_mm FLOAT, 
	source VARCHAR(10) NOT NULL, 
	is_rejected BOOLEAN NOT NULL, 
	PRIMARY KEY (detection_id), 
	FOREIGN KEY(image_id) REFERENCES inspection_images (image_id) ON DELETE CASCADE
);
CREATE INDEX ix_damage_detections_image_id ON damage_detections (image_id);

CREATE TABLE signatures (
	signature_id SERIAL NOT NULL, 
	report_id INTEGER NOT NULL, 
	customer_id INTEGER NOT NULL, 
	signer_name VARCHAR(100) NOT NULL, 
	signature_data TEXT NOT NULL, 
	ip_address VARCHAR(45) NOT NULL, 
	user_agent VARCHAR(255) NOT NULL, 
	signed_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (signature_id), 
	UNIQUE (report_id), 
	FOREIGN KEY(report_id) REFERENCES inspection_reports (report_id) ON DELETE CASCADE, 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id)
);

CREATE TABLE damage_comparisons (
	comparison_id SERIAL NOT NULL, 
	rental_id INTEGER NOT NULL, 
	pre_detection_id INTEGER, 
	post_detection_id INTEGER, 
	is_new_damage BOOLEAN NOT NULL, 
	damage_type VARCHAR(50) NOT NULL, 
	severity VARCHAR(30) NOT NULL, 
	description TEXT NOT NULL, 
	angle VARCHAR(50) NOT NULL, 
	iou FLOAT, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (comparison_id), 
	FOREIGN KEY(rental_id) REFERENCES rentals (rental_id) ON DELETE CASCADE, 
	FOREIGN KEY(pre_detection_id) REFERENCES damage_detections (detection_id) ON DELETE SET NULL, 
	FOREIGN KEY(post_detection_id) REFERENCES damage_detections (detection_id) ON DELETE SET NULL
);
CREATE INDEX ix_damage_comparisons_rental_id ON damage_comparisons (rental_id);

CREATE TABLE damage_assessments (
	assessment_id SERIAL NOT NULL, 
	comparison_id INTEGER NOT NULL, 
	reference_id INTEGER, 
	coverage_id INTEGER, 
	estimated_cost NUMERIC(10, 2) NOT NULL, 
	adjusted_cost NUMERIC(10, 2), 
	customer_responsibility NUMERIC(10, 2) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (assessment_id), 
	UNIQUE (comparison_id), 
	FOREIGN KEY(comparison_id) REFERENCES damage_comparisons (comparison_id) ON DELETE CASCADE, 
	FOREIGN KEY(reference_id) REFERENCES damage_references (reference_id), 
	FOREIGN KEY(coverage_id) REFERENCES coverage (coverage_id)
);

-- Storage bucket สำหรับภาพและรายงาน (public read)
insert into storage.buckets (id, name, public) values ('inspections','inspections', true) on conflict do nothing;