package Shortner.UrlShortner.entity;

import jakarta.persistence.*;
import java.time.Instant;

/**
 * Entity representing tracking analytics for redirects.
 * Maps to the 'analytics' table.
 */
@Entity
@Table(name = "analytics", indexes = {
    @Index(name = "idx_analytics_url_id", columnList = "url_id"),
    @Index(name = "idx_analytics_click_time", columnList = "clickTime")
})
public class Analytics {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String browser;
    private String os;
    private String device;
    private String ipAddress;
    private String referrer;

    @Column(nullable = false)
    private Instant clickTime;

    /**
     * Lazy loading is critical. Optional = false maps to a NOT NULL constraint on url_id.
     */
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "url_id", nullable = false)
    private Url url;

    @PrePersist
    protected void onCreate() {
        clickTime = Instant.now();
    }

    public Analytics() {}

    public Analytics(Long id, String browser, String os, String device, String ipAddress, String referrer, Instant clickTime, Url url) {
        this.id = id;
        this.browser = browser;
        this.os = os;
        this.device = device;
        this.ipAddress = ipAddress;
        this.referrer = referrer;
        this.clickTime = clickTime;
        this.url = url;
    }

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getBrowser() { return browser; }
    public void setBrowser(String browser) { this.browser = browser; }
    public String getOs() { return os; }
    public void setOs(String os) { this.os = os; }
    public String getDevice() { return device; }
    public void setDevice(String device) { this.device = device; }
    public String getIpAddress() { return ipAddress; }
    public void setIpAddress(String ipAddress) { this.ipAddress = ipAddress; }
    public String getReferrer() { return referrer; }
    public void setReferrer(String referrer) { this.referrer = referrer; }
    public Instant getClickTime() { return clickTime; }
    public void setClickTime(Instant clickTime) { this.clickTime = clickTime; }
    public Url getUrl() { return url; }
    public void setUrl(Url url) { this.url = url; }

    public static Builder builder() { return new Builder(); }

    public static class Builder {
        private Long id;
        private String browser;
        private String os;
        private String device;
        private String ipAddress;
        private String referrer;
        private Instant clickTime;
        private Url url;

        public Builder id(Long id) { this.id = id; return this; }
        public Builder browser(String browser) { this.browser = browser; return this; }
        public Builder os(String os) { this.os = os; return this; }
        public Builder device(String device) { this.device = device; return this; }
        public Builder ipAddress(String ipAddress) { this.ipAddress = ipAddress; return this; }
        public Builder referrer(String referrer) { this.referrer = referrer; return this; }
        public Builder clickTime(Instant clickTime) { this.clickTime = clickTime; return this; }
        public Builder url(Url url) { this.url = url; return this; }

        public Analytics build() {
            return new Analytics(id, browser, os, device, ipAddress, referrer, clickTime, url);
        }
    }
}
