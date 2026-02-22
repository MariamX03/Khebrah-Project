<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>إدارة المهام - منصة خبرة</title>
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="../../assets/css/company/dashboard.css">
    <link rel="stylesheet" href="../../assets/css/company/manage_tasks.css">
</head>
<body>

    <header class="main-header">
        <div class="header-container">
            <div class="header-right">
                <img src="../../assets/images/img_khebrah_logo_light.png" alt="خبرة" class="main-logo" style="height: 45px;">
                <div class="header-divider"></div>
                <div class="system-date"><?php echo date('Y/m/d'); ?></div>
            </div>
            
            <nav class="main-nav">
                <a href="dashboard.php" class="nav-item">نظرة عامة</a>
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
                            <a href="company_profile.php" class="menu-item">بيانات المنشأة</a>
                            <a href="../../api/logout.php" class="menu-item logout-link">تسجيل الخروج</a>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </header>

    <main class="manage-tasks-wrapper">
        <div class="page-header-flex">
            <h2 class="page-title">إدارة المهام المنشورة</h2>
            <button class="btn-white-action" onclick="location.href='create_task.php'">+ إضافة مهمة جديدة</button>
        </div>

        <section class="tasks-table-container">
            <table class="khebrah-table">
                <thead>
                    <tr>
                        <th>عنوان المهمة</th>
                        <th>تاريخ النشر</th>
                        <th>تاريخ الانتهاء</th>
                        <th>المتقدمين</th>
                        <th>الحالة</th>
                        <th>الإجراءات</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td class="task-title">-</td>
                        <td>-</td>
                        <td>-</td>
                        <td><span class="count-badge">0 مرشح</span></td>
                        <td><span class="status-tag waiting">في الانتظار</span></td>
                        <td class="actions-cell">
                             <button class="action-icon-btn" title="تعديل">📝</button>
                             <button class="action-icon-btn btn-delete" title="حذف">🗑️</button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </section>
    </main>

    <script>
        function toggleDropdown() {
            document.getElementById("userMenu").classList.toggle("show");
        }
        window.onclick = function(event) {
            if (!event.target.closest('.user-dropdown-container')) {
                var dropdowns = document.getElementsByClassName("dropdown-menu");
                for (var i = 0; i < dropdowns.length; i++) {
                    if (dropdowns[i].classList.contains('show')) {
                        dropdowns[i].classList.remove('show');
                    }
                }
            }
        }
    </script>
</body>
</html>