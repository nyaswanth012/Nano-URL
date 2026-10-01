package Shortner.UrlShortner.entity;

import jakarta.persistence.*;
import java.time.Instant;

/**
 * Entity representing a shortened URL mapping.
 * Maps to the 'urls' table in the database.
 */
@Entity
@Table(name = "urls", indexes = {
    @Index(name = "idx_urls_short_code", columnList = "shortCode")
})
public class Url {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /**
     * Set length to 2048 since maximum URL length supported by standard browsers is 2048 characters.
     */
    @Column(nullable = false, length = 2048)
    private String longUrl;

    /**
     * Stored unique code (e.g., generated Base62 hash or user custom alias).
     * Set to length 50 to accommodate custom aliases.
     */
    @Column(unique = true, nullable = false, length = 50)
    private String shortCode;

    @Column(nullable = false)
    private long clicks = 0L;

    @Column(nullable = false, updatable = false)
    private Instant createdAt;

    /**
     * Expiration date of the URL. Null means it never expires.
     */
    private Instant expirationDate;

    /**
     * Tracks when the URL was last accessed/redirected.
     */
    private Instant lastAccessed;

    /**
     * Lazy loading is critical here to prevent fetching owner user metadata
     * during high-speed redirect queries.
     * Nullable to allow guest (anonymous) URL generation.
     */
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id")
    private User user;

    @PrePersist
    protected void onCreate() {
        createdAt = Instant.now();
    }

    public Url() {}

    public Url(Long id, String longUrl, String shortCode, long clicks, Instant createdAt, Instant expirationDate, Instant lastAccessed, User user) {
        this.id = id;
        this.longUrl = longUrl;
        this.shortCode = shortCode;
        this.clicks = clicks;
        this.createdAt = createdAt;
        this.expirationDate = expirationDate;
        this.lastAccessed = lastAccessed;
        this.user = user;
    }

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getLongUrl() { return longUrl; }
    public void setLongUrl(String longUrl) { this.longUrl = longUrl; }

    public String getShortCode() { return shortCode; }
    public void setShortCode(String shortCode) { this.shortCode = shortCode; }

    public long getClicks() { return clicks; }
    public void setClicks(long clicks) { this.clicks = clicks; }

    public Instant getCreatedAt() { return createdAt; }
    public void setCreatedAt(Instant createdAt) { this.createdAt = createdAt; }

    public Instant getExpirationDate() { return expirationDate; }
    public void setExpirationDate(Instant expirationDate) { this.expirationDate = expirationDate; }

    public Instant getLastAccessed() { return lastAccessed; }
    public void setLastAccessed(Instant lastAccessed) { this.lastAccessed = lastAccessed; }

    public User getUser() { return user; }
    public void setUser(User user) { this.user = user; }

    public static Builder builder() { return new Builder(); }

    public static class Builder {
        private Long id;
        private String longUrl;
        private String shortCode;
        private long clicks = 0L;
        private Instant createdAt;
        private Instant expirationDate;
        private Instant lastAccessed;
        private User user;

        public Builder id(Long id) { this.id = id; return this; }
        public Builder longUrl(String longUrl) { this.longUrl = longUrl; return this; }
        public Builder shortCode(String shortCode) { this.shortCode = shortCode; return this; }
        public Builder clicks(long clicks) { this.clicks = clicks; return this; }
        public Builder createdAt(Instant createdAt) { this.createdAt = createdAt; return this; }
        public Builder expirationDate(Instant expirationDate) { this.expirationDate = expirationDate; return this; }
        public Builder lastAccessed(Instant lastAccessed) { this.lastAccessed = lastAccessed; return this; }
        public Builder user(User user) { this.user = user; return this; }

        public Url build() {
            return new Url(id, longUrl, shortCode, clicks, createdAt, expirationDate, lastAccessed, user);
        }
    }
}
