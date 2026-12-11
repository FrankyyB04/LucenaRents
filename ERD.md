```mermaid
erDiagram
    USER {
        int id PK
        string username
        string email
        string phone_number
        string role
        string barangay
        string landlord_status
        boolean is_account_suspended
    }

    USER_BLOCK {
        int id PK
        int blocker_id FK
        int blocked_id FK
        string reason
        datetime created_at
    }

    PROPERTY {
        int id PK
        int landlord_id FK
        string title
        string property_type
        string availability_status
        string barangay
        string street_address
        decimal latitude
        decimal longitude
        decimal monthly_rent
        decimal security_deposit
        int bedrooms
        int bathrooms
        boolean is_published
        boolean is_archived
    }

    PROPERTY_IMAGE {
        int id PK
        int property_id FK
        string image
        string caption
        boolean is_primary
        int order
    }

    SAVED_PROPERTY {
        int id PK
        int user_id FK
        int property_id FK
        datetime saved_at
    }

    RECENTLY_VIEWED {
        int id PK
        int user_id FK
        int property_id FK
        datetime viewed_at
    }

    HIDDEN_LISTING {
        int id PK
        int user_id FK
        int property_id FK
        datetime created_at
    }

    CONVERSATION {
        int id PK
        int property_id FK
        int renter_id FK
        int landlord_id FK
        string deal_stage
        datetime updated_at
    }

    MESSAGE {
        int id PK
        int conversation_id FK
        int sender_id FK
        string body
        boolean is_read
        datetime created_at
    }

    VIEWING_REQUEST {
        int id PK
        int property_id FK
        int renter_id FK
        date preferred_date
        string preferred_time
        string status
        string landlord_note
    }

    RENTAL_RECORD {
        int id PK
        int property_id FK
        int renter_id FK
        int landlord_id FK
        string status
        date start_date
        date end_date
        decimal monthly_rent
        boolean move_out_requested
    }

    REVIEW {
        int id PK
        int property_id FK
        int reviewer_id FK
        int rating
        string comment
    }

    USER_REVIEW {
        int id PK
        int reviewed_user_id FK
        int reviewer_id FK
        string role_reviewed
        int rating
        string comment
    }

    NOTIFICATION {
        int id PK
        int recipient_id FK
        int viewing_request_id FK
        string title
        string message
        string link
        boolean is_read
    }

    PROPERTY_REPORT {
        int id PK
        int property_id FK
        int reporter_id FK
        string reason
        string status
    }

    CONTACT_MESSAGE {
        int id PK
        int sender_id FK
        string full_name
        string email
        string subject
        boolean is_resolved
    }

    USER ||--o{ USER_BLOCK : "blocks"
    USER ||--o{ PROPERTY : "lists"
    PROPERTY ||--o{ PROPERTY_IMAGE : "has photos"
    USER ||--o{ SAVED_PROPERTY : "bookmarks"
    PROPERTY ||--o{ SAVED_PROPERTY : "saved in"
    USER ||--o{ RECENTLY_VIEWED : "views"
    PROPERTY ||--o{ RECENTLY_VIEWED : "viewed by"
    USER ||--o{ HIDDEN_LISTING : "hides"
    PROPERTY ||--o{ HIDDEN_LISTING : "hidden by"
    PROPERTY ||--o{ CONVERSATION : "topic of"
    USER ||--o{ CONVERSATION : "participates in"
    CONVERSATION ||--o{ MESSAGE : "contains"
    USER ||--o{ MESSAGE : "sends"
    PROPERTY ||--o{ VIEWING_REQUEST : "scheduled for"
    USER ||--o{ VIEWING_REQUEST : "requests"
    VIEWING_REQUEST ||--o{ NOTIFICATION : "triggers"
    USER ||--o{ NOTIFICATION : "receives"
    PROPERTY ||--o{ RENTAL_RECORD : "leased under"
    USER ||--o{ RENTAL_RECORD : "rents / manages"
    PROPERTY ||--o{ REVIEW : "receives"
    USER ||--o{ REVIEW : "writes"
    USER ||--o{ USER_REVIEW : "rates / rated"
    PROPERTY ||--o{ PROPERTY_REPORT : "flagged in"
    USER ||--o{ PROPERTY_REPORT : "submits"
    USER ||--o{ CONTACT_MESSAGE : "sends"
```