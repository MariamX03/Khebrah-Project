<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>لوحة التحكم - منصة خبرة</title>
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="../../assets/css/company/dashboard.css">
</head>
<body>

    <header class="main-header">
        <div class="header-container">
            <div class="header-right">
                <div class="logo-area">
                    <img src="../../assets/images/img_khebrah_logo_light.png" alt="خبرة" class="main-logo">
                </div>
                <div class="header-divider"></div>
                <div class="system-date">
                    <span class="date-value"><?php echo date('Y/m/d'); ?></span>
                </div>
            </div>

            <nav class="main-nav">
                <a href="dashboard.php" class="nav-item active">نظرة عامة</a>
                <a href="candidate_review.php" class="nav-item">استكشاف الكوادر</a>
            </nav>

            <div class="header-left">
                <div class="user-dropdown-container">
                    <div class="dropdown-trigger" onclick="toggleDropdown()">
                        <span class="arrow-icon">▼</span>
                        <div class="user-details">
                            <span class="u-name">اسم المنشأة</span>
                            <span class="u-role">مسؤول التوظيف</span>
                        </div>
                        <div class="u-avatar">C</div>
                    </div>
                    
                    <div class="dropdown-menu" id="userMenu">
                        <div class="menu-items-wrapper">
                            <a href="dashboard.php" class="menu-item">الصفحة الرئيسية</a>
                            <a href="manage_tasks.php" class="menu-item">إدارة المهام</a>
                            <a href="candidate_review.php" class="menu-item">سجل الترشيحات</a>
                            <a href="#" class="menu-item">التقارير المتقدمة</a>
                            <a href="company_profile.php" class="menu-item">بيانات المنشأة</a>
                            <a href="#" class="menu-item logout-link">تسجيل الخروج</a>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </header>

    <main class="dashboard-wrapper">
        <section class="hero-section">
            <div class="hero-card">
                <div class="hero-text">
                    <h1>لوحة التحكم والتقارير</h1>
                    <p>متابعة مؤشرات أداء المهام وتحليل الكفاءات المهنية وفق معايير التقييم الآلي.</p>
                </div>
                <button class="btn-create-elevated" onclick="location.href='create_task.php'">
                    <span>+</span> إنشاء مهمة جديدة
                </button>
            </div>

            <div class="search-bar-clean">
                <input type="text" placeholder="البحث عن الكفاءات، المهام، أو المتقدمين...">
                <button class="search-gray-btn">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <circle cx="11" cy="11" r="8"></circle>
                        <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                    </svg>
                </button>
            </div>
        </section>

        <section class="stats-container">
            <div class="stats-grid">
                <div class="stat-box clickable" onclick="location.href='manage_tasks.php'">
                    <span class="s-label">المهام النشطة</span>
                    <span class="s-value">0</span>
                    <span class="s-link">عرض المهام ←</span>
                </div>
                <div class="stat-box clickable" onclick="location.href='candidate_review.php'">
                    <span class="s-label">إجمالي المتقدمين</span>
                    <span class="s-value">0</span>
                    <span class="s-link">عرض الترشيحات ←</span>
                </div>
                <div class="stat-box">
                    <span class="s-label">طلبات مكتملة</span>
                    <span class="s-value">0</span>
                </div>
                <div class="stat-box highlight">
                    <span class="s-label">متوسط جودة الأداء</span>
                    <span class="s-value">--</span>
                </div>
            </div>
        </section>

        <div class="bottom-grid">
            <section class="data-card">
                <div class="card-head"><h4>توصيات الذكاء الاصطناعي</h4></div>
                <div class="card-body">
                    <p class="empty-msg">لا توجد بيانات متاحة للعرض حالياً.</p>
                </div>
            </section>
            
            <section class="data-card">
                <div class="card-head"><h4>أحدث العمليات</h4></div>
                <div class="card-body">
                    <p class="empty-msg">لا توجد عمليات مسجلة حالياً.</p>
                </div>
            </section>
        </div>
    </main>

    <script>
        function toggleDropdown() {
            document.getElementById("userMenu").classList.toggle("show");
        }
        window.onclick = function(event) {
            if (!event.target.closest('.user-dropdown-container')) {
                document.getElementById("userMenu").classList.remove('show');
            }
        }
    </script>
</body>
</html>